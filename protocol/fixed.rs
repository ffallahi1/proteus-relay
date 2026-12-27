// Fixed upstream: the remote peer can never select the server's egress socket.
use std::io::{self, Read};
use std::net::SocketAddr;
use std::path::PathBuf;
use std::pin::Pin;
use std::sync::Arc;
use std::task::{Context as Cx, Poll};
use std::time::Duration;

use anyhow::{Context, ensure};
use clap::{Args, ValueEnum};
use tokio::io::{AsyncRead, AsyncWrite, ReadBuf};
use tokio::net::tcp::{OwnedReadHalf, OwnedWriteHalf};
use tokio::net::{TcpListener, TcpStream, ToSocketAddrs};
use tokio::sync::{Notify, Semaphore};
use tokio::time::{sleep, timeout};

use crate::lang::Role;
use crate::lang::compiler::Compiler;
use crate::lang::ir::bridge::OldCompile;
use crate::net::{NetStream, client, server};

/// Longest a public peer may hold a slot before the transport has delivered it to the gateway.
/// The gateway drops a connection without a TLS handshake after five seconds, so no peer that
/// could still be admitted is refused here.
const HANDSHAKE: Duration = Duration::from_secs(10);
/// Longest a public peer may hold a slot after the gateway has finished with it.
const DRAIN: Duration = Duration::from_secs(30);

/// What the supervisor needs to know about one TCP stream while the interpreter owns it.
#[derive(Default)]
struct Events {
    /// The transport wrote to this stream.
    written: Notify,
    /// The peer of this stream closed it, or it failed.
    ended: Notify,
}

/// A TCP stream that reports [`Events`] and is otherwise transparent.
struct Watched(TcpStream, Arc<Events>);
struct WatchedRead(OwnedReadHalf, Arc<Events>);
struct WatchedWrite(OwnedWriteHalf, Arc<Events>);

impl Watched {
    fn new(stream: TcpStream) -> (Self, Arc<Events>) {
        let events = Arc::new(Events::default());
        (Self(stream, events.clone()), events)
    }
}

impl AsyncRead for WatchedRead {
    fn poll_read(
        mut self: Pin<&mut Self>,
        cx: &mut Cx<'_>,
        buf: &mut ReadBuf<'_>,
    ) -> Poll<io::Result<()>> {
        let before = buf.filled().len();
        let result = Pin::new(&mut self.0).poll_read(cx, buf);
        let ended = match &result {
            Poll::Ready(Ok(())) => buf.filled().len() == before && buf.remaining() > 0,
            Poll::Ready(Err(_)) => true,
            Poll::Pending => false,
        };
        if ended {
            self.1.ended.notify_one();
        }
        result
    }
}

impl AsyncWrite for WatchedWrite {
    fn poll_write(
        mut self: Pin<&mut Self>,
        cx: &mut Cx<'_>,
        buf: &[u8],
    ) -> Poll<io::Result<usize>> {
        let result = Pin::new(&mut self.0).poll_write(cx, buf);
        if matches!(result, Poll::Ready(Ok(n)) if n > 0) {
            self.1.written.notify_one();
        }
        result
    }

    fn poll_flush(mut self: Pin<&mut Self>, cx: &mut Cx<'_>) -> Poll<io::Result<()>> {
        Pin::new(&mut self.0).poll_flush(cx)
    }

    fn poll_shutdown(mut self: Pin<&mut Self>, cx: &mut Cx<'_>) -> Poll<io::Result<()>> {
        Pin::new(&mut self.0).poll_shutdown(cx)
    }
}

// The interpreter takes both streams by their halves and never reads or writes the whole one.
impl AsyncRead for Watched {
    fn poll_read(
        mut self: Pin<&mut Self>,
        cx: &mut Cx<'_>,
        buf: &mut ReadBuf<'_>,
    ) -> Poll<io::Result<()>> {
        Pin::new(&mut self.0).poll_read(cx, buf)
    }
}

impl AsyncWrite for Watched {
    fn poll_write(
        mut self: Pin<&mut Self>,
        cx: &mut Cx<'_>,
        buf: &[u8],
    ) -> Poll<io::Result<usize>> {
        Pin::new(&mut self.0).poll_write(cx, buf)
    }

    fn poll_flush(mut self: Pin<&mut Self>, cx: &mut Cx<'_>) -> Poll<io::Result<()>> {
        Pin::new(&mut self.0).poll_flush(cx)
    }

    fn poll_shutdown(mut self: Pin<&mut Self>, cx: &mut Cx<'_>) -> Poll<io::Result<()>> {
        Pin::new(&mut self.0).poll_shutdown(cx)
    }
}

impl NetStream for Watched {
    type ReadHalf = WatchedRead;
    type WriteHalf = WatchedWrite;

    fn into_split(self) -> (WatchedRead, WatchedWrite) {
        let (r, w) = self.0.into_split();
        (WatchedRead(r, self.1.clone()), WatchedWrite(w, self.1))
    }

    async fn connect<A: ToSocketAddrs + std::fmt::Debug + Send>(addr: A) -> io::Result<Self> {
        Ok(Self::new(TcpStream::connect(addr).await?).0)
    }

    fn name(&self) -> String {
        NetStream::name(&self.0)
    }
}

/// Returns once a public peer has no further claim to its slot: it left or stalled before the
/// transport reached the gateway, or the gateway closed the session and the peer kept the
/// connection. Without this, the interpreter waits on such a peer for the full lifetime below.
async fn expired(public: Arc<Events>, gateway: Arc<Events>) {
    tokio::select! {
        biased;
        () = gateway.written.notified() => {}
        () = public.ended.notified() => return,
        () = sleep(HANDSHAKE) => return,
    }
    gateway.ended.notified().await;
    sleep(DRAIN).await;
}

#[derive(Clone, Copy, ValueEnum)]
pub enum Side {
    Client,
    Server,
}

#[derive(Args)]
pub struct FixedArgs {
    pub role: Side,
    pub protocol: PathBuf,
    #[arg(long)]
    pub listen: SocketAddr,
    #[arg(long)]
    pub connect: SocketAddr,
}

pub async fn run(args: FixedArgs) -> anyhow::Result<()> {
    let client = matches!(args.role, Side::Client);
    ensure!(
        if client {
            args.listen.ip().is_loopback()
        } else {
            args.connect.ip().is_loopback()
        },
        "Local application endpoint must be loopback"
    );
    let role = if client { Role::Client } else { Role::Server };
    let spec = Compiler::parse_path(args.protocol.to_str().context("PSF path encoding")?, role)
        .map_err(|_| anyhow::anyhow!("PSF compilation failed"))?;
    let listener = TcpListener::bind(args.listen).await?;
    let slots = Arc::new(Semaphore::new(64));
    // The supervisor owns stdin. Its exit must also stop this listener.
    std::thread::spawn(|| {
        let _ = std::io::stdin().read(&mut [0u8]);
        std::process::exit(0);
    });
    println!("READY {}", listener.local_addr()?);
    loop {
        let (inbound, _) = listener.accept().await?;
        let Ok(permit) = slots.clone().try_acquire_owned() else {
            continue;
        };
        let proto = spec.clone();
        tokio::spawn(async move {
            let _permit = permit;
            let Ok(Ok(outbound)) =
                timeout(Duration::from_secs(8), TcpStream::connect(args.connect)).await
            else {
                return;
            };
            // Do not hold small interactive or TLS handshake writes for a later segment.
            if inbound.set_nodelay(true).is_err() || outbound.set_nodelay(true).is_err() {
                return;
            }
            let transfer = async {
                if client {
                    let _ = client::drive_io_direct(inbound, outbound, proto).await;
                } else {
                    let (inbound, public) = Watched::new(inbound);
                    let (outbound, gateway) = Watched::new(outbound);
                    tokio::select! {
                        _ = server::drive_io_direct(inbound, outbound, proto) => {}
                        () = expired(public, gateway) => {}
                    }
                }
            };
            let _ = timeout(Duration::from_secs(3600), transfer).await;
        });
    }
}

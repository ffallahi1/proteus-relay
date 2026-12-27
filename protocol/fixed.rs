// Fixed upstream: the remote peer can never select the server's egress socket.
use std::io::Read;
use std::net::SocketAddr;
use std::path::PathBuf;
use std::sync::Arc;
use std::time::Duration;

use anyhow::{Context, ensure};
use clap::{Args, ValueEnum};
use tokio::net::{TcpListener, TcpStream};
use tokio::sync::Semaphore;
use tokio::time::timeout;

use crate::lang::Role;
use crate::lang::compiler::Compiler;
use crate::lang::ir::bridge::OldCompile;
use crate::net::{client, server};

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
                    let _ = server::drive_io_direct(inbound, outbound, proto).await;
                }
            };
            let _ = timeout(Duration::from_secs(3600), transfer).await;
        });
    }
}

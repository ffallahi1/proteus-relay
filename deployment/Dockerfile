FROM python:3.12.16-slim-trixie
WORKDIR /opt/relay
COPY requirements.lock packages/proteus_relay_service-0.1.3-py3-none-any.whl ./
RUN python -m pip install --no-cache-dir --require-hashes -r requirements.lock && python -m pip install --no-deps ./*.whl
COPY bin/proteus /opt/relay/bin/proteus
ENV RELAY_PROTEUS=/opt/relay/bin/proteus PYTHONDONTWRITEBYTECODE=1
USER 65532:65532
ENTRYPOINT ["proteus-relay","--state","/state"]
CMD ["serve","--listen","127.0.0.1"]

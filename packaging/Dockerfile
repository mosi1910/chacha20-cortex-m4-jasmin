FROM nixos/nix:2.35.4-amd64

RUN printf '\nexperimental-features = nix-command flakes\nsandbox = false\n' >> /etc/nix/nix.conf
RUN set -eu; mkdir -p /opt; \
    pkgs=github:NixOS/nixpkgs/5e2a59a5b1a82f89f2c7e598302a9cacebb72a67; \
    nix profile install --profile /opt/host \
      "$pkgs#git" "$pkgs#openssl" "$pkgs#python3" "$pkgs#gnumake"

ENV PATH="/opt/host/bin:${PATH}"
WORKDIR /opt/project
COPY release/ /opt/project/
COPY baseline/ /opt/baseline/
COPY revisions.json bench_emulated.py entrypoint.sh /opt/package/

RUN make setup && \
    nix develop ./.course/ecsw-assignments-public \
      --profile /opt/dev --command true

ENTRYPOINT ["/bin/sh", "/opt/package/entrypoint.sh"]
CMD ["verify"]

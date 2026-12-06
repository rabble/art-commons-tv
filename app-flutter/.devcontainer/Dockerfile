FROM ubuntu:22.04

ENV DEBIAN_FRONTEND="noninteractive" \
    SDK_URL="https://github.com/lg-flutter-webos/flutter-webos.git"

RUN apt-get update && apt-get install -y --no-install-recommends \
      ca-certificates \
      clang \
      cmake \
      curl \
      file \
      git \
      git-lfs \
      gnupg \
      libglu1-mesa \
      libgtk-3-0 \
      libgtk-3-dev \
      liblzma-dev \
      libstdc++-10-dev \
      make \
      ninja-build \
      pkg-config \
      python3 \
      python3-pip \
      python-is-python3 \
      sudo \
      unzip \
      wget \
      xz-utils && \
    apt-get autoremove -y && apt-get clean && rm -rf /var/lib/apt/lists/*

# Node.js 16 + @webos-tools/cli (ares / ares-package) per LG webOS CLI requirements.
RUN curl -fsSL https://deb.nodesource.com/setup_16.x | bash - && \
    apt-get install -y --no-install-recommends nodejs && \
    apt-get clean && rm -rf /var/lib/apt/lists/*

# webOS NDK toolchain (lg-flutter-webos/ndk).
# Building requires explicit acceptance via --build-arg WEBOS_NDK_ACCEPT_EULA=1.
ARG WEBOS_NDK_VERSION=11.2.0
ARG WEBOS_NDK_ACCEPT_EULA
ENV NDK_BASE_URL="https://github.com/lg-flutter-webos/ndk/releases/download" \
    WEBOS_NDK_ROOT="/opt/webos-ndk" \
    WEBOS_FLUTTER_NDK_ENV="/opt/webos-ndk/active/env-setup"
COPY webos-ndk /usr/local/bin/webos-ndk
RUN chmod +x /usr/local/bin/webos-ndk

ARG USER_UID=1000
ARG USER_GID=1000
RUN groupadd --gid ${USER_GID} vscode 2>/dev/null || true; \
    useradd -ms /bin/bash -G sudo --uid ${USER_UID} --gid ${USER_GID} vscode && \
    echo "vscode ALL=(ALL) NOPASSWD:ALL" >> /etc/sudoers && \
    mkdir -p /opt/webos-ndk && \
    chown vscode:vscode /opt/webos-ndk && \
    git config --system --add safe.directory '*'

USER vscode
WORKDIR /home/vscode

ENV NPM_CONFIG_PREFIX="/home/vscode/.npm-global"
ENV PATH="/home/vscode/.npm-global/bin:/home/vscode/flutter-webos/bin:${PATH}"

# Official lg-flutter-webos SDK
RUN git clone --depth 1 "${SDK_URL}" /home/vscode/flutter-webos && \
    test -f /home/vscode/flutter-webos/bin/flutter-webos && \
    chmod +x /home/vscode/flutter-webos/bin/flutter-webos && \
    command -v flutter-webos >/dev/null

# Official webOS CLI (ares / ares-package)
RUN npm install -g @webos-tools/cli && \
    ares -V && \
    command -v ares-package >/dev/null

# Official webOS NDK (fails unless WEBOS_NDK_ACCEPT_EULA=1 is passed at build time)
RUN WEBOS_NDK_ACCEPT_EULA="${WEBOS_NDK_ACCEPT_EULA}" webos-ndk install "${WEBOS_NDK_VERSION}" && \
    webos-ndk use "${WEBOS_NDK_VERSION}" && \
    test -f "${WEBOS_FLUTTER_NDK_ENV}"

# Pre-download webOS Flutter engine artifacts and enable custom devices
RUN flutter-webos precache -f && \
    flutter-webos config --enable-custom-devices && \
    (flutter-webos doctor -v || true)

WORKDIR /workspace/app-flutter

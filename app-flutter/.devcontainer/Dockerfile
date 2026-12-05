FROM ubuntu:24.04

ARG WEBOS_NDK_ACCEPT_EULA=1
ENV DEBIAN_FRONTEND=noninteractive
ENV WEBOS_NDK_ACCEPT_EULA=${WEBOS_NDK_ACCEPT_EULA}
ENV FLUTTER_WEBOS_HOME=/opt/flutter-webos
ENV PATH="${FLUTTER_WEBOS_HOME}/bin:${PATH}"

RUN apt-get update && apt-get upgrade -y && \
    apt-get install -y --no-install-recommends \
      ca-certificates \
      clang \
      cmake \
      curl \
      file \
      git \
      git-lfs \
      libgtk-3-0 \
      libgtk-3-dev \
      ninja-build \
      pkg-config \
      python3 \
      unzip \
      xz-utils && \
    rm -rf /var/lib/apt/lists/*

RUN git lfs install --system && \
    git config --global --add safe.directory "${FLUTTER_WEBOS_HOME}" && \
    git config --global --add safe.directory /workspace && \
    git config --global --add safe.directory /workspace/app-flutter && \
    git clone --depth 1 https://github.com/lg-flutter-webos/flutter-webos.git "${FLUTTER_WEBOS_HOME}" && \
    flutter-webos --version && \
    flutter-webos precache

WORKDIR /workspace/app-flutter

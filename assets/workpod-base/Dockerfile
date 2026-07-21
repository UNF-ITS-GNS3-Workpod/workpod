FROM ubuntu:22.04

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update && apt-get install -y \
    bash \
    sudo \
    vim \
    nano \
    git \
    python3 \
    python3-pip \
    python3-venv \
    curl \
    wget \
    unzip \
    zip \
    make \
    tree \
    less \
    file \
    iproute2 \
    iputils-ping \
    dnsutils \
    traceroute \
    net-tools \
    netcat-openbsd \
    tcpdump \
    htop \
    jq \
    tmux \
    rsync \
    ca-certificates \
    tzdata \
    locales \
 && apt-get clean \
 && rm -rf /var/lib/apt/lists/*

CMD ["/bin/bash"]

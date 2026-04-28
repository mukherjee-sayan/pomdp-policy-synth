FROM ubuntu:24.04

# basic tools 
RUN apt-get update && \
    apt-get install -y graphviz python3 python3-pip python3-venv cmake build-essential git bash libboost-all-dev && \
    rm -rf /var/lib/apt/lists/*

# dependencies for Storm
RUN apt-get update && \
    apt-get install -y automake make libarchive-dev libboost-dev libcln-dev libginac-dev libglpk-dev libgmp-dev libxerces-c-dev libz3-dev m4

# set working directory
WORKDIR /artifact/

# Build DESPOT
RUN git clone https://github.com/debrajrc/despot.git
WORKDIR /artifact/despot
RUN mkdir -p build
WORKDIR /artifact/despot/build
RUN cmake .. -DCMAKE_INSTALL_PREFIX=../install
RUN make -j$(nproc) && make install

# Clone modified version of STORM for DESPOT
WORKDIR /artifact/
RUN git clone https://gitlab.com/debrajrc/storm-pomdp-mealy-machines.git

# Build Carl-storm
WORKDIR /artifact/storm-pomdp-mealy-machines
RUN git clone https://github.com/stormchecker/carl-storm.git
WORKDIR /artifact/storm-pomdp-mealy-machines/carl-storm
RUN mkdir -p build
WORKDIR /artifact/storm-pomdp-mealy-machines/carl-storm/build
RUN cmake ..
RUN make && make test

# All set to build the modified version of STORM
RUN mkdir -p build
WORKDIR /artifact/storm-pomdp-mealy-machines/build
RUN cmake .. -DSTORM_USE_CLN_EA=OFF -DSTORM_USE_CLN_RF=OFF -DFETCHCONTENT_SOURCE_DIR_CARL=../carl-storm
RUN make resources -j$(nproc)
RUN make storm 
RUN make binaries 

# Python packages
WORKDIR /artifact/
RUN python3 -m venv /artifact/venv
ENV PATH="/artifact/venv/bin:$PATH"
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the content of the current repository into the Docker image
COPY . .

# Set the entrypoint
ENTRYPOINT ["/bin/bash"]

docker run -it --rm public.ecr.aws/lambda/python:3.12 /bin/bash
docker run -it --rm -v "$PWD":/var/task amazonlinux:2 /bin/bash

yum install -y tar gzip unzip wget python3-pip
yum install -y openssl-devel

# Inside the container
yum install -y gcc openssl-devel bzip2-devel libffi-devel zlib-devel wget make
wget https://www.python.org/ftp/python/3.12.0/Python-3.12.0.tgz
tar xzf Python-3.12.0.tgz
cd Python-3.12.0
./configure --enable-optimizations --with-openssl=/usr/include/openssl
./configure --enable-optimizations
make altinstall
python3.12 --version

python3.12 -m pip install --target=./python pypdf docx2txt python-docx sentencepiece

# clean
rm -rf Python-3.12.0
tar xzf Python-3.12.0.tgz
cd Python-3.12.0

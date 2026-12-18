# DeepStream 9.2: the version NVIDIA documents for Windows (WSL2)
FROM ghcr.io/nvidia/deepstream:9.2-triton-multiarch
ENV PIP_BREAK_SYSTEM_PACKAGES=1
RUN /opt/nvidia/deepstream/deepstream/user_additional_install.sh
RUN apt-get update && apt-get install -y python3-pip libpython3.12 gstreamer1.0-rtsp
RUN pip3 install /opt/nvidia/deepstream/deepstream/service-maker/python/pyservicemaker*.whl pyyaml psycopg2-binary
WORKDIR /app
COPY . .
ENTRYPOINT ["python3", "-u", "pipeline.py"]

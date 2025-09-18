    FROM public.ecr.aws/lambda/python:3.12

    # Create a directory for your dependencies
    RUN mkdir -p /opt/python

    # Copy your requirements.txt (if applicable)
    COPY requirements.txt /opt/python/

    # Install dependencies into the /opt/python directory
    RUN pip install -r /opt/python/requirements.txt -t /opt/python/lib/python3.12/site-packages/

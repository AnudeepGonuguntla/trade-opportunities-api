FROM python:3.10-slim

WORKDIR /code

COPY ./requirements.txt /code/requirements.txt

RUN pip install --no-cache-dir --upgrade -r /code/requirements.txt

COPY ./ /code/

# Run fastAPI on port 8000 (Render provides PORT environment variable)
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]

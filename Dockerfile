FROM python:3.14.7-slim

RUN apt update && apt install -y ffmpeg; apt clean

RUN mkdir -p /data
WORKDIR /data

COPY ./requirements.txt .
RUN pip install -r ./requirements.txt

COPY ./cleanspeech.py .
COPY ./input .

CMD [ "python", "cleanspeech.py" ]
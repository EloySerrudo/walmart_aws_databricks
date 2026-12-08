FROM apache/airflow:3.4.0-python3.13
USER root
RUN apt-get update && apt-get install -y gcc && apt-get clean
USER airflow
COPY requirements.txt .
RUN pip install --no-cache-dir "apache-airflow==${AIRFLOW_VERSION}" -r requirements.txt

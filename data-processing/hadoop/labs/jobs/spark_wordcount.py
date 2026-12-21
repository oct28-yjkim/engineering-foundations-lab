#!/usr/bin/env python3
"""Spark on YARN 단어 세기: spark-submit --master yarn spark_wordcount.py 입력 출력
HDFS 입력을 읽어 단어별 합계를 HDFS에 쓰고, 상위 3개와 실행 위치(드라이버·실행기 호스트)를 출력합니다."""
import socket
import sys

from pyspark.sql import SparkSession, functions as F

src, dst = sys.argv[1], sys.argv[2]
spark = SparkSession.builder.appName("spark-wordcount").getOrCreate()
sc = spark.sparkContext
lines = spark.read.text(src)
counts = (lines.select(F.explode(F.split("value", " ")).alias("word"))
          .where("word != ''").groupBy("word").count())
counts.write.mode("overwrite").option("sep", "\t").csv(dst)
top = spark.read.option("sep", "\t").csv(dst).toDF("word", "count") \
    .orderBy(F.col("count").cast("long").desc()).limit(3).collect()
print("입력 파티션:", lines.rdd.getNumPartitions())
for r in top:
    print(r.word, r["count"])
print("드라이버 호스트:", socket.gethostname(), "| master:", sc.master, "| deploy-mode:", sc.getConf().get("spark.submit.deployMode"))
hosts = sorted({e.host() for e in sc._jsc.sc().statusTracker().getExecutorInfos()} - {sc.getConf().get("spark.driver.host")})
print("실행기 호스트:", " ".join(hosts) if hosts else "(종료됨)")
spark.stop()

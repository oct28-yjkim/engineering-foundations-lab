# 가상 서점 장애 실습 준비 / Bookstore lab setup

[8개 사건 / Eight cases](../README.md) · [기초 예제 / Starter examples](basics.md) · [실행 기록 / Validation](validation.md)

<details class="skydive" markdown="1">
<summary>Skydive와 연습하기 / Practice with Skydive</summary>

**실습 목표** 실행 환경에 맞는 첫 실습을 고릅니다.

**Goal** Choose an exercise that fits your environment.

1. **Skydive에 요청** “결론은 숨기고 내 가설을 반박할 질문을 하나만 해 줘.”<br>**Ask Skydive** “Keep the answer hidden. Ask one question that challenges my hypothesis.”
2. **직접 실습** 예상값을 먼저 적은 다음, 기록이나 실행 결과와 대조하세요.<br>**Try it** Predict a value, then check it against the evidence or the output.
3. **결과 확인** 예측과 달랐던 값 하나 또는 가설을 기각할 조건 하나를 말하세요.<br>**Check** Name one surprise or one observation that would rule out your hypothesis.

[Skydive 사용법 / Skydive guide](../../../foundations/preparation.md#skydive)

</details>

설치 없이 풀 때는 본문의 접힌 관측 기록을 사용합니다. 아래 명령은 실습을 직접 실행할 때만 필요합니다. 저장소를 내려받아 최상위 폴더의 Linux 또는 WSL2 터미널에서 실행합니다. Python 3.10 이상이 필요합니다.

Use the evidence panels for a browser-only exercise. To reproduce an incident, download the repository and run the commands at the repository root on Linux or WSL2 with Python 3.10 or newer.

## Linux 심화 09–16 / Senior Linux probes

[40개 질문 / All 40 questions](../linux/README.md) · [실습 코드 / Probe source](linux_probe.py)

Linux 또는 WSL2의 개인 실습 환경에서 Python 3 표준 라이브러리로 실행합니다. Docker와 관리자 권한은 필요 없습니다. 관찰값은 호스트마다 다릅니다. 실제 장애를 유발하지 않으며 가상 사건의 수치를 재현하는 도구가 아닙니다.

Use Python 3 on a personal Linux or WSL2 environment. No Docker or elevated privileges are needed. The probes illustrate local behavior. They do not trigger the simulated failures or reproduce the incident numbers.

```bash
python3 job-interview/systems/labs/linux_probe.py all
```

마지막 인자를 `cpu`, `memory`, `disk`, `process`, `fd`, `network`, `container`, `profile`로 바꿔 하나만 실행하세요. 임시 파일 12개, 자식 하나, 로컬 소켓은 종료할 때 정리합니다. 네트워크 실습은 루프백만 사용합니다.

Replace the last argument with one topic to run it alone. The probes clean up twelve temporary files, one child process and local sockets. The TCP exercise stays on loopback.

PSI가 없거나 제어 그룹을 확인할 수 없는 환경에서는 해당 수치가 없다고 표시합니다. 본문에 언급된 `pidstat`와 `iostat`는 선택 도구입니다. 설치하지 않고도 표본으로 답할 수 있습니다.

Missing PSI or inaccessible control groups are reported explicitly. The sysstat tools mentioned in the articles are optional. You can answer from the sample records alone.

## 운영체제 관찰 / Linux observations

[관찰 프로그램 / Source](observe.py)은 표준 라이브러리만 사용합니다. 파일 한 개와 루프백 연결은 실행 후 닫힙니다. 부하 측정은 현재 시스템을 읽고, 대기열 모형은 외부 요청을 보내지 않습니다.

The script uses the standard library. It closes its temporary file and loopback connections. The load exercise samples the host and the queue model runs offline.

```bash
python3 job-interview/systems/labs/observe.py all
```

개별 실행은 마지막 인자를 `log`, `sockets`, `cpu`, `queue` 중 하나로 바꾸세요.

To run just one exercise, replace the last argument with one of the four case names above.

## 게이트웨이와 데이터베이스 / Gateway and database

[Docker Compose 설정 / Configuration](compose.yaml)과 [실행기 / Runner](web.py)는 로컬 Docker Compose v2를 사용합니다. 첫 실행은 이미지를 내려받으므로 네트워크와 여유 공간이 필요합니다. 클라우드 요금은 없습니다. 운영 서버에서 실행하지 마세요.

The runner needs local Docker Compose v2. Allow network access and disk space for the first image pull. No cloud account or fees are required. Run in a local lab environment.

```bash
docker compose version
python3 job-interview/systems/labs/web.py all
```

마지막 인자로 `gateway`, `dns`, `php`, `mysql`을 선택할 수 있습니다. 웹 실습은 로컬 임시 포트 하나를 사용합니다. DB는 네트워크를 분리하고 임시 파일 시스템에만 데이터를 둡니다. 설정에 적힌 연습용 계정은 다른 환경에서 재사용하지 마세요.

Select an individual case with the last argument. The gateway binds to an ephemeral loopback port. MySQL runs without an external network and stores data in memory. Keep practice credentials local to this disposable setup.

**정리 / Cleanup**　실행기는 매번 새 프로젝트를 만들고 종료할 때 해당 컨테이너와 볼륨을 정리합니다. 강제 중단 시 처음 출력된 프로젝트 이름과 일치하는지 `docker compose ls -a`로 확인한 뒤 아래 명령에서 PROJECT를 해당 이름으로 바꿉니다.

Each run creates a unique project and removes its containers and volumes on exit. After a forced interruption, match the printed project name against the Compose list before substituting it for PROJECT below.

```bash
docker compose -p PROJECT -f job-interview/systems/labs/compose.yaml --profile sql --profile dns down -v
```

**진단 / Troubleshooting**　시작에 실패하면 로컬 Docker 엔진과 Compose 버전을 확인합니다. 정상 단계부터 시간 초과가 나면 다른 부하를 멈추고 다시 측정하세요. 400ms는 이 실습에서 조건을 분리하기 위한 값입니다.

If setup fails, check the local Docker engine and Compose version. If the healthy baseline times out, stop competing work and repeat the test. The 400 ms threshold is specific to this experiment.

[검증된 전체 주문 경로 / Full bookstore stack](../../../observability/distributed-performance/labs/stack.md) · [실습 SQL / Query fixture](orders.sql)

# Cinder 데이터 수명과 복구 LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표** 인스턴스와 볼륨의 수명 → 복구한 파일과 원본의 일치 여부

1. **Skydive에 요청** “이 문서에서 ‘인스턴스와 볼륨의 수명’에 해당하는 부분을 짚어 줘. 결과는 내가 예상한 뒤 한 단계씩 확인해 줘.”
2. **직접 실습** 준비 조건을 확인하고 아래 절차에서 한 단계만 선택하세요. 시작 상태를 기록하고 실습 환경에서 그 단계만 직접 수행하세요.
3. **결과 확인** **복구한 파일과 원본의 일치 여부**에 주목하세요. “내 기록에서 판단의 근거를 짚어 줘.” 예상과 다르면 처음 어긋난 단계로 돌아가세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[← 이 코스의 학습 순서·다음 단계](../learning-path.md)

[첫 LAB](first-cloud.md)의 별도 1GiB 합성 데이터 볼륨과 원장을 사용합니다. **host의 디스크가 아니라 해당 게스트 안에서** 파일시스템 명령을 실행합니다. root disk·기존 데이터 디스크는 대상이 아닙니다. 장치 식별을 확신할 수 없으면 format하지 않습니다.

## 1. attachment와 게스트 장치를 대조

호스트 CLI에서 `osc volume show "$VOLUME_ID"`의 ID·size·attachments를 확인하고, 게스트에서 연결 전후 `lsblk -o NAME,PATH,SIZE,TYPE,FSTYPE,MOUNTPOINTS,SERIAL`을 비교합니다. `ls -l /dev/disk/by-id/`의 식별자, hypervisor/attachment 정보, 새로 나타난 크기를 함께 사용합니다. 볼륨 UUID가 serial에서 잘릴 수 있어 한 가지 단서만으로 결정하지 않습니다. `/dev/vdb`라는 이름은 예시조차 정답으로 사용하지 않습니다.

전용 새 디스크임을 확인한 후 실제 장치 경로를 `LAB_DEVICE`로 지정합니다. 아래 format 단계는 데이터를 지우는 **최초 한 번의 수동 작업**입니다. 재연결·복구에서는 절대 반복하지 않습니다.

```bash
export LAB_DEVICE=REPLACE_VERIFIED_NEW_GUEST_DISK_PATH
lsblk -f "$LAB_DEVICE"
sudo wipefs --no-act "$LAB_DEVICE"
# Only after confirming a new, empty, unmounted synthetic volume:
sudo mkfs.ext4 "$LAB_DEVICE"
sudo mkdir -p /mnt/openstack-lab
sudo mount "$LAB_DEVICE" /mnt/openstack-lab
printf 'openstack-volume-record-001\n' | sudo tee /mnt/openstack-lab/record.txt
sha256sum /mnt/openstack-lab/record.txt
sudo blkid "$LAB_DEVICE"
```

checksum과 파일시스템 UUID를 게스트 밖의 원장에 남깁니다. root filesystem에 잘못 파일을 쓴 경우를 배제하도록 `findmnt /mnt/openstack-lab`의 source를 확인합니다. `in-use`만으로 mount 성공을 판정하지 않습니다.

## 2. 분리·새 VM 연결·검산

게스트에서 파일을 사용하는 프로세스를 멈추고 다음을 실행합니다.

```bash
sync
sudo umount /mnt/openstack-lab
```

호스트에서 `osc server remove volume "$SERVER_ID" "$VOLUME_ID"`를 수행하고, 최대 5분 내 `available`·attachment 없음과 게스트 장치 제거를 확인합니다. 실패하면 force detach/reset-state로 건너뛰지 않습니다. 게스트 mount·Compute·Cinder attachment를 대조합니다.

volume이 분리된 후 기존 VM을 삭제합니다. 이 LAB의 VM은 Glance image로 부팅했고 별도 데이터 볼륨을 이미 분리했습니다. boot-from-volume의 delete-on-termination 설정을 실험한 것으로 일반화하지 않습니다.

```bash
osc server remove floating ip "$SERVER_ID" "$FIP_ADDRESS"
osc server delete --wait "$SERVER_ID"
```

[첫 LAB](first-cloud.md)의 동일 image/flavor/network/key/SG/cloud-init으로 대체 VM을 한 번 생성해 **새 SERVER_ID**를 기록합니다. ACTIVE·초기화 성공 후 기존 FIP를 새 VM에 연결하고, 기존 VOLUME_ID를 새 VM에 attach합니다. 게스트에서 장치를 다시 식별하고 **기존 파일시스템 UUID**를 확인한 뒤 mount합니다. `mkfs`를 다시 실행하지 않습니다. 동일 경로의 파일 내용과 checksum이 원장과 같아야 합니다.

**정답:** old/new server UUID는 다르고, volume UUID·파일시스템 UUID·파일 checksum은 같습니다. HTTP marker·SSH도 다시 확인합니다. 이 결과는 VM 교체 시 볼륨 보존 증거이며 스토리지 backend 자체 장애에 대한 복구 증거가 아닙니다.

## 3. snapshot과 backup 확장

서비스와 backend가 지원될 때 별도 합성 볼륨으로 수행합니다. 앱을 정지하거나 flush·quiesce한 일관성 시점을 기록합니다. 단순 파일 실습과 PostgreSQL 실행 중 snapshot의 정합성은 다릅니다.

| 실험 | 검증할 것 | 반례 |
| --- | --- | --- |
| volume snapshot→새 volume | 새 UUID, 동일 시점의 파일 checksum | snapshot 이후 쓴 데이터가 포함될 것이라 가정 |
| Cinder backup→새 volume | backup 서비스·저장 위치·복원 완료와 데이터 정답 | snapshot이 backend 상실도 견딘다고 가정 |
| DB 논리/물리 backup→새 DB | 일관된 row count·업무 불변식·복구 시점 | volume attach 성공으로 DB 복구 완료 선언 |

backup 서비스 미설치라면 준비/설계로 남깁니다. 현재 볼륨을 지우는 방식으로 복원 실험을 시작하지 않고 독립 새 볼륨에서 검증합니다. snapshot·backup·복원 volume UUID는 모두 원장에 추가하고 보존/삭제 결정을 기록합니다.

[Cinder 운영 문서](https://docs.openstack.org/cinder/2026.1/admin/index.html), [volume backup CLI](https://docs.openstack.org/python-openstackclient/2026.1/cli/command-objects/volume-backup.html)를 사용합니다.

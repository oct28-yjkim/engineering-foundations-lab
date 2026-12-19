#!/usr/bin/env bash
# Stanford CS336 과제 리포(공개, MIT 라이선스)의 테스트 데이터를 고정 커밋으로 내려받습니다.
set -euo pipefail
: "${CS336_DATA:?source ai-models/cs336/labs/env.sh 먼저}"
RAW=https://raw.githubusercontent.com/stanford-cs336
A1=a158843b20107949f1a8d7df1b05cd33b9166712   # assignment1-basics
A3=03e9372992e913061b9e78b5cfcb62ad8a87de35   # assignment3-scaling
A4=0555bea66369872d912652debf10b115ca0688c8   # assignment4-data
A5=c2734a26308710949fe13226960a1e8cece94b7e   # assignment5-alignment
get() {  # get <리포> <커밋> <경로> <저장 이름>
  local out="$CS336_DATA/$4"
  [ -s "$out" ] && return 0
  mkdir -p "$(dirname "$out")"
  curl -fsSL --retry 3 -o "$out.tmp" "$RAW/$1/$2/$3" && mv "$out.tmp" "$out"
}
get assignment1-basics  $A1 tests/fixtures/tinystories_sample_5M.txt       a1/tinystories_5M.txt
get assignment1-basics  $A1 tests/fixtures/corpus.en                       a1/corpus.en
get assignment1-basics  $A1 tests/fixtures/train-bpe-reference-merges.txt  a1/ref-merges.txt
get assignment1-basics  $A1 tests/fixtures/train-bpe-reference-vocab.json  a1/ref-vocab.json
get assignment3-scaling $A3 data/isoflops_curves.json                      a3/isoflops_curves.json
get assignment4-data    $A4 tests/fixtures/moby.html                       a4/moby.html
get assignment4-data    $A4 tests/fixtures/low_quality_cc.txt              a4/low_quality_cc.txt
get assignment4-data    $A4 tests/fixtures/high_quality_wiki_reference.txt a4/high_quality_wiki.txt
for f in pytorch_license.txt rails_mit_license.txt react_mit_license.txt; do
  get assignment4-data $A4 tests/fixtures/documents_with_fuzzy_duplicates/$f a4/fuzzy/$f
done
for i in 1 2 3 4 5; do
  get assignment4-data $A4 tests/fixtures/documents_with_line_duplicates/doc$i.txt a4/lines/doc$i.txt
done
get assignment5-alignment $A5 data/gsm8k/test.jsonl                         a5/gsm8k_test.jsonl
du -sh "$CS336_DATA" | sed 's/^/데이터 위치: /'

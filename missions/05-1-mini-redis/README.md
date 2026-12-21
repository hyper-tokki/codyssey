# 미션 5-1 변형 · 찾는 데이터를 바로바로 꺼내 주는 저장소 만들기 (mini-Redis)

> **상태:** ✅ 완료 · 테스트 18개 통과
>
> [← 저장소 메인으로](../../README.md)

Python 표준 라이브러리만으로 만든 인메모리 키-값 저장소입니다.
문자열/리스트/해시 타입, TTL 만료, LRU 제거, JSON 스냅샷 영속성,
TCP 서버 동시 접속까지 Redis의 핵심 동작을 작게 재현했습니다.

## 구조

```text
05-1-mini-redis/
├── mini_redis/
│   ├── store.py        # 코어: OrderedDict + 락, TTL, LRU, 통계
│   ├── protocol.py     # 명령 파싱/응답 형식, MULTI/EXEC, INFO
│   ├── persistence.py  # JSON 스냅샷 저장(임시 파일 교체)/복원
│   └── server.py       # TCP 서버 + 대화형 CLI(repl/client)
├── tests/test_store.py # unittest 18개
├── benchmark.py        # SET/GET 벤치마크
└── docs/learning-notes.md
```

## 실행 방법

```bash
# TCP 서버 (기본 127.0.0.1:6390, 스냅샷 주기 저장)
python -m mini_redis.server serve --port 6390 --snapshot data/snapshot.json

# 다른 터미널에서 접속
python -m mini_redis.server client --port 6390

# 서버 없이 대화형 CLI
python -m mini_redis.server repl
```

서버 옵션: `--host`, `--port`, `--max-items`(기본 1000),
`--snapshot`(JSON 경로), `--snapshot-interval`(초, 기본 10).
종료(Ctrl+C) 시에도 스냅샷을 저장하고, 시작 시 자동 복원합니다.

## 명령어

| 명령 | 설명 | 응답 예 |
| --- | --- | --- |
| `PING [msg]` | 연결 확인 | `PONG` |
| `SET key value [EX 초]` | 문자열 저장, EX로 만료 지정 | `OK` |
| `GET key` | 조회, 없으면 `(nil)` | `"value"` |
| `DEL key [key ...]` | 삭제한 개수 | `(integer) 1` |
| `EXISTS key [key ...]` | 존재하는 키 개수 | `(integer) 1` |
| `KEYS 패턴` | 패턴(`*`, `user:*`)에 맞는 키 목록 | 번호 목록 |
| `FLUSHALL` | 전체 삭제 | `OK` |
| `TTL key` | 남은 만료 시간(초). 없음 `-2`, 무기한 `-1` | `(integer) 59` |
| `EXPIRE key 초` | 기존 키에 만료 설정 | `(integer) 1` |
| `TYPE key` | 값 타입 | `string`/`list`/`hash`/`none` |
| `LPUSH key 값 [값 ...]` | 리스트 왼쪽 삽입, 길이 반환 | `(integer) 2` |
| `RPOP key` | 리스트 오른쪽 꺼내기, 비면 `(nil)` | `"job1"` |
| `LRANGE key 시작 끝` | 범위 조회(음수 인덱스 가능) | 번호 목록 |
| `HSET key 필드 값 [필드 값 ...]` | 해시 저장, 새 필드 수 반환 | `(integer) 2` |
| `HGET key 필드` | 해시 조회, 없으면 `(nil)` | `"hypertokki"` |
| `HGETALL key` | 해시 전체 | 필드/값 번호 목록 |
| `INFO` | 통계(키 수, hit/miss, 제거/만료 수 등) | `# Stats` … |
| `MULTI` / `EXEC` / `DISCARD` | 명령 큐잉 후 일괄 실행 | `QUEUED` → 결과 목록 |
| `QUIT` | 연결 종료 | `OK` |

값에 공백이 있으면 큰따옴표로 감쌉니다: `SET greeting "hello world"`.
타입이 맞지 않는 명령은 `(error) WRONGTYPE ...`로 응답합니다.

## 스크린샷

REPL을 실제 구동해 SET/GET/TTL, 리스트, 해시, INFO 명령을 실행한 출력입니다.

![REPL 명령 실행](screenshots/commands.svg)

## 동작 방식

- **TTL 만료**: 조회 시 검사(lazy)와 서버의 1초 주기 정리(active)를
  함께 씁니다. 조회 시 검사는 정확한 응답을, 주기 정리는 아무도
  조회하지 않는 만료 키의 메모리 회수를 담당합니다.
  만료 시각은 `time.monotonic` 기준이라 시스템 시간 변경에 안전합니다.
- **LRU 제거**: 항목 수가 `--max-items`를 넘으면 만료된 키를 먼저
  정리하고, 그래도 넘치면 가장 오래 사용하지 않은 키부터 제거합니다.
  `GET` 등 접근 시 사용 순서가 갱신됩니다.
- **영속성**: 변경분이 있을 때만 주기적으로 JSON 스냅샷을 저장합니다.
  임시 파일에 쓰고 `os.replace`로 교체해 쓰는 도중 죽어도
  기존 스냅샷이 깨지지 않습니다. TTL은 "남은 초"로 저장해
  재시작 후에도 만료가 이어집니다.
- **동시성**: 전역 상태는 저장소 인스턴스 하나이며 모든 클라이언트
  스레드가 공유합니다. 저장소 내부 락(RLock)이 명령 단위 원자성을
  보장하고, MULTI 큐 같은 세션 상태는 연결별로 분리했습니다.

## 벤치마크

`python benchmark.py 10000` (코어 직접 호출, 2026-12-21 측정, 2회 실행):

| 연산 | 횟수 | 소요 시간 | 처리량 |
| --- | ---: | ---: | ---: |
| SET | 10,000 | 0.0219~0.0227초 | 약 440,000~457,000 ops/s |
| GET | 10,000 | 0.0111~0.0113초 | 약 883,000~904,000 ops/s |

해시 테이블 기반이라 키 개수와 무관하게 평균 O(1)로 동작합니다.
TCP 경유 시에는 네트워크/직렬화 비용이 추가됩니다.

## 테스트

```bash
python -m unittest discover -s tests -v
```

18개 테스트: 기본 명령, nil/오류 응답, TTL 만료(조회 시/주기 정리),
LRU 제거 순서와 GET 갱신, 리스트/해시, 타입 오류, 스냅샷 복원,
동시 접근(스레드 8개), TCP 클라이언트 2개 동시 접속과 상태 공유,
INFO, MULTI/EXEC.

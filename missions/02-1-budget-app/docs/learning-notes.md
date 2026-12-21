# 미션 2-1 학습 노트

용돈 기입장을 만들면서 익힌 Python 개념 정리입니다.

## dataclass

`@dataclass`를 붙이면 `__init__`, `__repr__`, `__eq__` 같은 메서드를 자동으로
만들어 줍니다. 필드 이름과 타입만 선언하면 되므로 데이터 구조가 한눈에 보입니다.

```python
@dataclass
class Transaction:
    id: int
    type: str
    date: str
    amount: int
    category: str
    memo: str = ""
    tags: list[str] = field(default_factory=list)  # 가변 기본값은 field로!
```

- 리스트 같은 가변 객체를 기본값으로 직접 쓰면 모든 인스턴스가 같은 리스트를
  공유하는 버그가 생깁니다. `field(default_factory=list)`로 매번 새로 만듭니다.
- `__post_init__`은 생성 직후 자동 호출됩니다. 여기에 검증을 넣어 두면
  "잘못된 거래 객체" 자체가 만들어질 수 없어서, 나머지 코드가 모델을 믿고
  쓸 수 있습니다. (금액이 음수, 날짜 형식이 틀림, 타입이 income/expense가 아님 등)
- `dataclasses.asdict()`로 dict 변환이 쉬워 JSON 저장과 잘 맞습니다.

## 제너레이터

`yield`를 쓰는 함수는 값을 한 번에 다 만들지 않고, 요청받을 때마다 하나씩
내놓는 제너레이터가 됩니다.

```python
def iter_transactions(self) -> Iterator[Transaction]:
    for item in self._read_json(self.transactions_path, []):
        yield Transaction.from_dict(item)
```

- 호출 쪽은 `for t in service.iter_transactions():`처럼 한 건씩 스트리밍으로
  처리할 수 있고, `next()`로 한 건만 꺼내는 것도 가능합니다.
- 검색/요약처럼 "전체를 훑으며 조건 검사"하는 로직과 잘 맞습니다.
  중간에 멈추면 나머지 변환 비용도 들지 않습니다.
- 단, 한 번 다 소비하면 다시 쓸 수 없습니다. 다시 필요하면 새로 호출해야 합니다.

## 데코레이터

데코레이터는 원래 함수 코드를 고치지 않고 앞뒤에 공통 동작을 끼워 넣는
문법입니다. `@데코레이터`를 함수 위에 붙이면 그 함수를 감싼 새 함수로 교체됩니다.

```python
def log_execution(func):
    @functools.wraps(func)   # 원래 함수 이름/문서를 유지
    def wrapper(*args, **kwargs):
        logger.info("[실행] %s 시작", func.__name__)
        try:
            result = func(*args, **kwargs)
        except Exception as exc:
            logger.warning("[실행] %s 실패: %s", func.__name__, exc)
            raise
        logger.info("[실행] %s 완료", func.__name__)
        return result
    return wrapper
```

- 이 프로젝트에서는 실행 로그(`log_execution`)와 시간 측정(`measure_time`)
  두 개를 만들어 추가/수정/삭제/검색/요약 같은 주요 함수에 붙였습니다.
- `functools.wraps`를 빼먹으면 감싼 함수의 이름이 `wrapper`로 바뀌어
  로그와 디버깅이 헷갈립니다.
- 데코레이터를 여러 개 쌓으면 아래쪽부터 적용됩니다.
  (`@log_execution` 위에 `@measure_time`이면 시간 측정이 안쪽)

## atomic write (원자적 쓰기)

JSON 파일을 직접 덮어쓰는 도중 프로그램이 죽으면 파일이 반쯤 쓰인 상태로
깨질 수 있습니다. atomic write는 이 문제를 피하는 기법입니다.

1. 같은 폴더에 임시 파일을 만들어 내용을 전부 쓴다.
2. `flush` + `os.fsync`로 디스크에 확실히 기록한다.
3. `os.replace(임시파일, 원본)`으로 한 번에 교체한다.

```python
fd, tmp_name = tempfile.mkstemp(dir=path.parent, suffix=".tmp")
with os.fdopen(fd, "w", encoding="utf-8") as f:
    json.dump(data, f, ensure_ascii=False, indent=2)
    f.flush()
    os.fsync(f.fileno())
os.replace(tmp_name, path)
```

- `os.replace`는 같은 파일시스템 안에서 원자적으로 동작하므로, 교체 전에는
  옛 파일이, 교체 후에는 새 파일이 온전히 존재합니다. 중간 상태가 없습니다.
- 임시 파일은 반드시 원본과 같은 폴더에 만들어야 합니다.
  다른 파일시스템이면 복사가 되어 원자성이 깨집니다.
- 실패하면 임시 파일을 지워 찌꺼기가 남지 않게 합니다.

## 그 밖에

- **id 중복 방지**: 거래를 지워도 id를 재사용하지 않도록 `settings.json`에
  `last_id`를 저장하고, 발급할 때마다 1씩 올려 먼저 저장합니다.
- **깨진 JSON 처리**: 파일이 없으면 빈 데이터로 시작, 깨져 있으면 안내 후
  사용자가 선택하게 했습니다. 깨진 파일은 `.broken`으로 보관해 복구 여지를 남깁니다.
- **계층 분리**: 화면(main) → 로직(services) → 저장(storage)으로 나눠,
  테스트는 화면 없이 services/storage만으로 돌릴 수 있게 했습니다.

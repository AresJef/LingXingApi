"""离线测量 SDK 字段与组合响应的批量验证耗时。"""

from __future__ import annotations

import argparse
import json
import math
import platform
import statistics
import subprocess
from itertools import cycle, islice
from pathlib import Path
from time import perf_counter_ns
from typing import Annotated

import pydantic
import pydantic_core
from pydantic import (
    AfterValidator,
    BaseModel,
    BeforeValidator,
    TypeAdapter,
    ValidationError,
)
from rstimes import parse_str

from lingxingapi import fields, utils
from lingxingapi.base.schema import FlattenDataRecords


class Row(BaseModel):
    count: fields.IntOrNone2Zero
    amount: fields.FloatOrNone2Zero
    name: fields.StrOrNone2Blank
    tags: fields.ListOrNone2Empty[str]


class Response(FlattenDataRecords):
    data: list[Row]
    total: int


def normalize_date(value: str) -> str:
    return utils._format_date(parse_str(value, default=utils.DEFAULT_DATE))


def split_csv(value: str | None) -> list[str]:
    if value is None or value == "":
        return []
    return value.split(",")


def scenarios():
    integers = [1, 42, "37"]
    numbers = [1, 12.5, "3.25"]
    invalid = [True, False, math.nan, math.inf, -math.inf, {}, []]
    # 名称、基线类型、有效输入、稀疏输入、异常输入。所有版本使用相同输入。
    primitives = [
        ("IntOrNone2Zero", fields.IntOrNone2Zero, integers, [None, ""], [{}, "x"]),
        ("FloatOrNone2Zero", fields.FloatOrNone2Zero, numbers, [None, ""], [{}, "x"]),
        (
            "StrOrNone2Blank",
            fields.StrOrNone2Blank,
            ["blue", "12"],
            [None, ""],
            [1, {}],
        ),
        (
            "ListOrNone2Empty",
            fields.ListOrNone2Empty[str],
            [["a", "b"]],
            [None, []],
            [1, [2]],
        ),
        (
            "NonNegativeInt",
            pydantic.NonNegativeInt,
            integers,
            [None, ""],
            [-1, *invalid],
        ),
        (
            "NonBoolNonNegativeInt",
            pydantic.NonNegativeInt,
            integers,
            [None, ""],
            [-1, *invalid],
        ),
        ("NonBoolInt", int, [-2, *integers], [None, ""], invalid),
        (
            "NonNegativeFloat",
            pydantic.NonNegativeFloat,
            numbers,
            [None, ""],
            [-1, *invalid],
        ),
        ("FiniteNumber", int | float, numbers, [None, ""], invalid),
        (
            "FiniteNumberOrStr",
            str | int | float,
            [*numbers, "USD"],
            [None, ""],
            invalid,
        ),
        (
            "ResponseDateStr",
            Annotated[str, AfterValidator(normalize_date)],
            ["2024-02", "2024-02-29"],
            [None, ""],
            [False, {}, "invalid"],
        ),
        (
            "CommaSeparatedList",
            Annotated[list[str], BeforeValidator(split_csv)],
            ["red,blue", "a,, a,a"],
            [None, ""],
            [1, False, []],
        ),
    ]
    # 响应组始终调用当前 SDK，用共享响应别名的可用性区分版本。
    response_mode = "candidate" if hasattr(fields, "ResponseDateStr") else "baseline"
    for name, fallback, dense, sparse, reject in primitives:
        # 已有响应类型直接使用本树的具体注解，保留列表元素类型。
        if name in {
            "IntOrNone2Zero",
            "FloatOrNone2Zero",
            "StrOrNone2Blank",
            "ListOrNone2Empty",
        }:
            target = fallback
            mode = response_mode
        else:
            target = getattr(fields, name, fallback)
            if name == "CommaSeparatedList" and target.__parameters__:
                target = target[str]
            mode = "baseline" if target is fallback else "candidate"
        yield name, mode, TypeAdapter(target), dense, sparse, reject

    def response(count, amount, name, tags):
        row = dict(count=count, amount=amount, name=name, tags=tags)
        return {"data": {"records": [row], "total": 1}}

    yield (
        "FlattenDataRecords",
        response_mode,
        Response,
        [response(5, 3.5, "red", ["a"]), response("2", "3", "blue", ["b"])],
        [response(None, None, None, None), response("", "", "", [])],
        [response({}, [], 1, False)],
    )


def rejection_type(name: str, mode: str, distribution: str) -> type[Exception]:
    # 财务原验证器对该批非字符串直接调用 split，未进入 Pydantic 错误构造。
    if (name, mode, distribution) == ("CommaSeparatedList", "baseline", "reject"):
        return AttributeError
    return ValidationError


def measure(validate, batch, args, expected_error):
    samples = []
    for index in range(args.warmup + args.rounds):
        rejected = 0
        start = perf_counter_ns()
        for value in batch:
            try:
                validate(value)
            except expected_error:
                rejected += 1
        elapsed = (perf_counter_ns() - start) / 1e6
        if index >= args.warmup:
            samples.append(elapsed)
    median = statistics.median(samples)
    return dict(
        median_ms=median,
        min_ms=min(samples),
        p95_ms=sorted(samples)[math.ceil(len(samples) * 0.95) - 1],
        ops_per_sec=len(batch) * 1000 / median,
        rejected_per_batch=rejected,
    )


def run(args):
    results = {}
    for name, mode, target, dense, sparse, reject in scenarios():
        if isinstance(target, TypeAdapter):
            paths = {"python": target.validate_python, "json": target.validate_json}
        else:
            paths = {
                "python": target.model_validate,
                "json": target.model_validate_json,
            }
        distributions = {
            "dense": dense,
            "sparse-null": sparse * 4 + dense[:1],
            "mixed": dense + sparse,
            "reject": reject,
        }
        for path, validate in paths.items():
            for distribution, values in distributions.items():
                if path == "json":
                    # Pydantic 的 JSON 解析器支持 NaN 和正负 Infinity。
                    values = [json.dumps(value) for value in values]
                batch = list(islice(cycle(values), args.batch_size))
                key = f"{name}/{path}/{distribution}"
                expected_error = rejection_type(name, mode, distribution)
                result = measure(validate, batch, args, expected_error)
                if distribution == "dense" and result["rejected_per_batch"]:
                    raise ValueError(f"{key} 有效输入被拒绝")
                results[key] = dict(mode=mode, **result)
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--quick", action="store_true", help="缩小默认采样规模")
    parser.add_argument("--rounds", type=int)
    parser.add_argument("--warmup", type=int)
    parser.add_argument("--batch-size", type=int)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--compare", type=Path)
    parser.add_argument("--max-regression-pct", type=float, default=15.0)
    parser.add_argument(
        "--fail-on-regression", action="store_true", help="仅同模式耗时增幅超过阈值时退出 1"
    )
    args = parser.parse_args()
    if args.rounds is None:
        args.rounds = 2 if args.quick else 7
    if args.warmup is None:
        args.warmup = 1 if args.quick else 2
    if args.batch_size is None:
        args.batch_size = 500 if args.quick else 15000
    if args.rounds < 1 or args.warmup < 0 or args.batch_size < 1:
        parser.error("轮数与批量必须为正，预热轮数不能为负")
    if not math.isfinite(args.max_regression_pct) or args.max_regression_pct < 0:
        parser.error("阈值必须是非负有限数")
    if args.fail_on_regression and not args.compare:
        parser.error("--fail-on-regression 需要 --compare")
    config = dict(rounds=args.rounds, warmup=args.warmup, batch_size=args.batch_size)
    if args.compare:
        baseline = json.loads(args.compare.read_text(encoding="utf-8"))
        if baseline["config"] != config:
            parser.error("采样参数不同，请使用相同参数")
    head = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=Path(__file__).resolve().parent, text=True
    ).strip()
    results = run(args)
    snapshot = dict(
        git_head=head,
        python_version=platform.python_version(),
        pydantic_version=pydantic.__version__,
        pydantic_core_version=pydantic_core.__version__,
        config=config,
        scenarios=results,
    )
    same_mode_regressions = 0
    if args.compare:
        same_mode_total = 0
        cross_mode_regressions = 0
        cross_mode_total = 0
        previous = baseline["scenarios"]
        if previous.keys() != results.keys():
            parser.error("场景集合不同")
        print("scenario  mode  median_ratio  change  rejected_before/after")
        for key, result in results.items():
            old = previous[key]
            ratio = result["median_ms"] / old["median_ms"]
            delta = (ratio - 1) * 100
            regressed = delta > args.max_regression_pct
            if old["mode"] == result["mode"]:
                same_mode_total += 1
                same_mode_regressions += regressed
            else:
                cross_mode_total += 1
                cross_mode_regressions += regressed
            print(
                f"{key}  {old['mode']}->{result['mode']}  {ratio:.3f}x  {delta:+.2f}%  "
                f"{old['rejected_per_batch']}/{result['rejected_per_batch']}"
            )
        print(
            f"same_mode_regressions={same_mode_regressions}/{same_mode_total} "
            f"cross_mode_regressions={cross_mode_regressions}/{cross_mode_total} "
            f"threshold={args.max_regression_pct}%"
        )
    if args.output or not args.compare:
        payload = json.dumps(snapshot, indent=2, allow_nan=False)
        if args.output:
            args.output.write_text(payload + "\n", encoding="utf-8")
        else:
            print(payload)
    return int(args.fail_on_regression and same_mode_regressions > 0)


if __name__ == "__main__":
    raise SystemExit(main())

from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, ClassVar, Self, cast

from pydantic import AliasChoices, BaseModel, Field, model_validator

from lingxingapi import errors
from lingxingapi.fields import (
    ListOrNone2Empty,
    ResponseMessage,
    ResponseTime,
    StrOrNone2Blank,
    default_response_time,
)


if TYPE_CHECKING:
    _ResponseErrors = ListOrNone2Empty[object]
else:
    # 离线契约检查用未绑定的元素类型识别尚无非空结构证据的错误列表。
    _ResponseErrors = ListOrNone2Empty


# Token 令牌 --------------------------------------------------------------------------------------------------------------------
class Token(BaseModel):
    # 接口的访问令牌
    access_token: str = Field(repr=False)
    # 用于续约 access_token 的更新令牌
    refresh_token: str = Field(repr=False)
    # 访问令牌的有效时间 (单位: 秒)
    expires_in: int


# 公用 Schema -------------------------------------------------------------------------------------------------------------------
class TagInfo(BaseModel):
    """商品的标签信息."""

    # 领星标签ID (GlobalTag.tag_id) [原字段 'global_tag_id']
    tag_id: int = Field(validation_alias="global_tag_id")
    # 领星标签名称 (GlobalTag.tag_name) [原字段 'tag_name']
    tag_name: str = Field(validation_alias="tag_name")
    # 领星标签颜色 (如: "#FF0000") [原字段 'color']
    tag_color: str = Field(validation_alias="color")


class AttachmentFile(BaseModel):
    """附件信息"""

    # 文件ID
    file_id: int
    # 文件名称
    file_name: str
    # 文件类型 (0: 未知, 1: 图片, 2: 压缩包)
    file_type: int = 0
    # 文件链接
    file_url: str = ""


class SpuProductAttribute(BaseModel):
    """SPU 商品属性"""

    attr_id: int = Field(description="商品属性 ID。")
    attr_name: str = Field(description="商品属性名称。")
    attr_value: str = Field(description="商品属性值。")


class CustomField(BaseModel):
    """自定义字段"""

    # 自定义字段ID
    field_id: int = Field(validation_alias="id")
    # 自定义字段名称
    field_name: str = Field(validation_alias="name")
    # 自定义字段值
    field_value: str = Field(validation_alias="val_text")


class BaseResponse(BaseModel):
    """基础响应数据"""

    # 状态码
    code: int = 0
    # 提示信息
    message: ResponseMessage = Field(default="success", validation_alias=AliasChoices("message", "msg"))
    # 错误信息
    errors: _ResponseErrors = Field(default_factory=list, validation_alias="error_details")
    # 请求链路id
    request_id: StrOrNone2Blank = ""
    # 响应时间
    response_time: ResponseTime = Field(default_factory=default_response_time)


class ResponseV1(BaseResponse):
    """响应数据 - 下划线命名"""

    # 响应数据量
    response_count: int = 0
    # 总数据量
    total_count: int = Field(0, validation_alias="total")
    # 响应数据
    data: object = None

    # - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -
    @model_validator(mode="after")
    def _set_count(self) -> Self:
        # 计算响应数据量
        if isinstance(self.data, list):
            self.response_count = len(self.data)
        elif isinstance(self.data, (dict, BaseModel)):
            self.response_count = 1
        else:
            return self

        # 调整总数据量
        if self.response_count > 0:
            self.total_count = max(self.total_count, self.response_count)
        return self


class ResponseV1Token(ResponseV1):
    """响应数据 - 下划线命名 + 分页游标 (next_token)"""

    # 分页游标
    next_token: StrOrNone2Blank = ""


class ResponseV1TraceId(ResponseV1):
    """响应数据 - request_id 替换为 traceId"""

    # 请求链路id
    request_id: StrOrNone2Blank = Field("", validation_alias="traceId")


class ResponseV2(ResponseV1):
    """响应数据 - 驼峰命名"""

    # 错误信息
    errors: _ResponseErrors = Field(default_factory=list, validation_alias="errorDetails")
    # 请求链路id
    request_id: StrOrNone2Blank = Field("", validation_alias="requestId")
    # 响应时间
    response_time: ResponseTime = Field(default_factory=default_response_time, validation_alias="responseTime")


class ResponseResult(BaseResponse):
    """响应结果"""

    # 响应结果
    data: Any = None


# 特殊 Schema -------------------------------------------------------------------------------------------------------------------
class FlattenDataMixin(BaseModel):
    """与 ResponseV1 组合，在模型验证前提取嵌套记录。"""

    _flatten_key: ClassVar[str]
    _hoist_total: ClassVar[bool] = False

    @model_validator(mode="before")
    @classmethod
    def _flatten_data(cls, data: dict[str, object]) -> dict[str, object]:
        """复制响应并提取嵌套列表，仅按配置提升总数。"""
        try:
            # 模型校验前只取值和比较，不强转原始 total 或改变异常路径。
            inner = cast(Mapping[str, object], data.get("data", {}))
            result = {**data, "data": inner.get(cls._flatten_key, [])}
            if cls._hoist_total:
                result["total"] = max(
                    cast(int, inner.get("total", 0)), cast(int, data.get("total", 0))
                )
            return result
        except (AttributeError, TypeError, ValueError):
            # 退出异常处理后再抛出，避免上下文持有原始响应。
            pass
        raise errors.ResponseDataError(cls.__name__, data=data)


class FlattenDataRecords(FlattenDataMixin):
    _flatten_key = "records"
    _hoist_total = True


class FlattenDataList(FlattenDataMixin):
    _flatten_key = "list"
    _hoist_total = True

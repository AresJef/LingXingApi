from __future__ import annotations

from collections.abc import Mapping
from typing import ClassVar, Self, cast

from pydantic import AliasChoices, BaseModel, Field, model_validator

from lingxingapi import errors
from lingxingapi.fields import (
    ListOrNone2Empty,
    ResponseMessage,
    ResponseTime,
    StrOrNone2Blank,
    default_response_time,
)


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

    tag_id: int = Field(
        description="领星标签 ID [原字段 'global_tag_id']",
        examples=[10001],
        # - - - - - - - - - -
        validation_alias="global_tag_id",
    )
    tag_name: str = Field(
        description="领星标签名称。",
        examples=["示例"],
    )
    tag_color: str = Field(
        description="领星标签颜色的十六进制色值 [原字段 'color']",
        examples=["#00B51E"],
        # - - - - - - - - - -
        validation_alias="color",
    )


class AttachmentFile(BaseModel):
    """附件信息"""

    file_id: int = Field(
        description="文件 ID。",
        examples=[10064],
    )
    file_name: str = Field(
        description="文件名称。",
        examples=["质检图片.jpg"],
    )
    file_type: int = Field(
        description="文件类型，0 表示未知，1 表示图片，2 表示压缩包。",
        examples=[1],
        # - - - - - - - - - -
        default=0,
    )
    file_url: str = Field(
        description="文件链接。",
        examples=["/api/file/previewimg/id/10064/type/0.html"],
        # - - - - - - - - - -
        default="",
    )


class SpuProductAttribute(BaseModel):
    """SPU 商品属性"""

    attr_id: int = Field(
        description="商品属性 ID。",
        examples=[10001],
    )
    attr_name: str = Field(
        description="商品属性名称。",
        examples=["示例"],
    )
    attr_value: str = Field(
        description="商品属性值。",
        examples=["示例"],
    )


class CustomField(BaseModel):
    """自定义字段"""

    field_id: int = Field(
        description="自定义字段 ID [原字段 'id']",
        examples=[10001],
        # - - - - - - - - - -
        validation_alias="id",
    )
    field_name: str = Field(
        description="自定义字段名称 [原字段 'name']",
        examples=["示例"],
        # - - - - - - - - - -
        validation_alias="name",
    )
    field_value: str = Field(
        description="自定义字段值 [原字段 'val_text']",
        examples=["示例"],
        # - - - - - - - - - -
        validation_alias="val_text",
    )


class BaseResponse(BaseModel):
    """基础响应数据"""

    # 状态码
    code: int = 0
    # 提示信息
    message: ResponseMessage = Field(default="success", validation_alias=AliasChoices("message", "msg"))
    # 错误信息
    errors: ListOrNone2Empty[object] = Field(default_factory=list, validation_alias="error_details")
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
    errors: ListOrNone2Empty[object] = Field(default_factory=list, validation_alias="errorDetails")
    # 请求链路id
    request_id: StrOrNone2Blank = Field("", validation_alias="requestId")
    # 响应时间
    response_time: ResponseTime = Field(default_factory=default_response_time, validation_alias="responseTime")


class ResponseResult(BaseResponse):
    """响应结果"""

    # 响应结果
    data: object = None


# 特殊 Schema -------------------------------------------------------------------------------------------------------------------
class FlattenDataMixin(BaseModel):
    """与 ResponseV1 组合，在模型验证前提取嵌套记录。"""

    _flatten_key: ClassVar[str]
    _hoist_total: ClassVar[bool] = False

    @model_validator(mode="before")
    @classmethod
    def _flatten_data(cls, data: dict[str, object]) -> dict[str, object]:
        """复制响应并提取嵌套记录，仅按配置提升总数。"""
        result: dict[str, object] | None = None
        try:
            if isinstance(data, (dict, Mapping)) and "data" in data:
                inner = data["data"]
                if isinstance(inner, (dict, Mapping)) and cls._flatten_key in inner:
                    result = {**data, "data": inner[cls._flatten_key]}
                    if cls._hoist_total:
                        result["total"] = max(
                            cast(int, inner.get("total", 0)), cast(int, data.get("total", 0))
                        )
                    return result
        except (AttributeError, KeyError, TypeError, ValueError):
            # 退出异常处理后再抛出，避免上下文持有原始响应。
            pass
        error = errors.ResponseDataError(cls.__name__, data=data)
        del data
        inner = result = None
        raise error


class FlattenDataRecords(FlattenDataMixin):
    _flatten_key = "records"
    _hoist_total = True


class FlattenDataList(FlattenDataMixin):
    _flatten_key = "list"
    _hoist_total = True

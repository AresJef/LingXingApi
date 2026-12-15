"""MSKU request regressions: synthetic inputs, real SDK sender, no network.

The frozen 168 parameter outcomes originate in the MSKU-only offline study
finance-income-mskus-parameters-2026-11-19, not another endpoint or live fixture.
"""
from __future__ import annotations
from Crypto.Cipher import AES


from collections.abc import AsyncIterator
from multidict import CIMultiDict
from typing import NoReturn
import asyncio
from contextlib import asynccontextmanager
from copy import deepcopy
import datetime
import inspect
import json
import socket
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from aiohttp import ClientSession
from lingxingapi import API, errors, utils
from lingxingapi.finance import schema
from lingxingapi.finance.api import FinanceAPI

_Packet = tuple[str, str, dict[str, object], CIMultiDict[str]]
_Transport = tuple[list[_Packet], dict[str, dict[str, object]]]

URL = "/bd/profit/report/open/report/msku/list"
BASE = {"start_date": "2026-10-01", "end_date": "2026-10-31"}
TOKEN = "synthetic-msku-token"
# Each row: label, encoded synthetic input, exact expected body or None, rejection.
# After the rsTimes migration, boolean date rows retain their inputs and must reject before transport.
CASES = [
    ('baseline-omitted', {'start_date': '2026-10-01', 'end_date': '2026-10-31'}, {'endDate': '2026-10-31', 'startDate': '2026-10-01'}, None),
    ('all-explicit-none', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'query_dimension': None, 'mids': None, 'sids': None, 'transaction_status': None, 'summarize': None, 'currency_code': None, 'search_value': None, 'offset': None, 'length': None}, {'endDate': '2026-10-31', 'startDate': '2026-10-01'}, None),
    ('start_date-0', {'start_date': None, 'end_date': '2026-10-31'}, None, 'InvalidParametersError'),
    ('start_date-1', {'start_date': '', 'end_date': '2026-10-31'}, None, 'InvalidParametersError'),
    ('start_date-2', {'start_date': '   ', 'end_date': '2026-10-31'}, None, 'InvalidParametersError'),
    ('start_date-3', {'start_date': 'not-a-date', 'end_date': '2026-10-31'}, None, 'InvalidParametersError'),
    ('start_date-4', {'start_date': '2026-10', 'end_date': '2026-10-31'}, {'endDate': '2026-10-31', 'startDate': '2026-10-01'}, None),
    ('start_date-5', {'start_date': '2026-02-30', 'end_date': '2026-10-31'}, {'endDate': '2026-10-31', 'startDate': '2026-02-28'}, None),
    ('start_date-6', {'start_date': {'python_type': 'date', 'iso': '2024-02-29'}, 'end_date': '2026-10-31'}, {'endDate': '2026-10-31', 'startDate': '2024-02-29'}, None),
    ('start_date-7', {'start_date': {'python_type': 'datetime', 'iso': '2026-10-15T12:30:00'}, 'end_date': '2026-10-31'}, {'endDate': '2026-10-31', 'startDate': '2026-10-15'}, None),
    ('start_date-8', {'start_date': {'python_type': 'datetime', 'iso': '2026-10-15T12:30:00+00:00'}, 'end_date': '2026-10-31'}, {'endDate': '2026-10-31', 'startDate': '2026-10-15'}, None),
    ('start_date-9', {'start_date': 1, 'end_date': '2026-10-31'}, {'endDate': '2026-10-31', 'startDate': '1970-01-01'}, None),
    ('start_date-10', {'start_date': [], 'end_date': '2026-10-31'}, None, 'InvalidParametersError'),
    ('start_date-11', {'start_date': True, 'end_date': '2026-10-31'}, None, 'InvalidParametersError'),
    ('start_date-missing', {'end_date': '2026-10-31'}, None, 'TypeError'),
    ('end_date-0', {'start_date': '2026-10-01', 'end_date': None}, None, 'InvalidParametersError'),
    ('end_date-1', {'start_date': '2026-10-01', 'end_date': ''}, None, 'InvalidParametersError'),
    ('end_date-2', {'start_date': '2026-10-01', 'end_date': '   '}, None, 'InvalidParametersError'),
    ('end_date-3', {'start_date': '2026-10-01', 'end_date': 'not-a-date'}, None, 'InvalidParametersError'),
    ('end_date-4', {'start_date': '2026-10-01', 'end_date': '2026-10'}, {'endDate': '2026-10-01', 'startDate': '2026-10-01'}, None),
    ('end_date-5', {'start_date': '2026-10-01', 'end_date': '2026-02-30'}, {'endDate': '2026-02-28', 'startDate': '2026-10-01'}, None),
    ('end_date-6', {'start_date': '2026-10-01', 'end_date': {'python_type': 'date', 'iso': '2024-02-29'}}, {'endDate': '2024-02-29', 'startDate': '2026-10-01'}, None),
    ('end_date-7', {'start_date': '2026-10-01', 'end_date': {'python_type': 'datetime', 'iso': '2026-10-15T12:30:00'}}, {'endDate': '2026-10-15', 'startDate': '2026-10-01'}, None),
    ('end_date-8', {'start_date': '2026-10-01', 'end_date': {'python_type': 'datetime', 'iso': '2026-10-15T12:30:00+00:00'}}, {'endDate': '2026-10-15', 'startDate': '2026-10-01'}, None),
    ('end_date-9', {'start_date': '2026-10-01', 'end_date': 1}, {'endDate': '1970-01-01', 'startDate': '2026-10-01'}, None),
    ('end_date-10', {'start_date': '2026-10-01', 'end_date': []}, None, 'InvalidParametersError'),
    ('end_date-11', {'start_date': '2026-10-01', 'end_date': True}, None, 'InvalidParametersError'),
    ('end_date-missing', {'start_date': '2026-10-01'}, None, 'TypeError'),
    ('reversed-dates', {'start_date': '2026-11-01', 'end_date': '2026-10-31'}, {'endDate': '2026-10-31', 'startDate': '2026-11-01'}, None),
    ('multi-year', {'start_date': '2024-01-01', 'end_date': '2026-10-31'}, {'endDate': '2026-10-31', 'startDate': '2024-01-01'}, None),
    ('day-span32', {'start_date': '2026-10-01', 'end_date': '2026-11-02'}, {'endDate': '2026-11-02', 'startDate': '2026-10-01'}, None),
    ('month-cross-boundary', {'start_date': '2026-10-01', 'end_date': '2026-11-01', 'query_dimension': 1}, {'endDate': '2026-11', 'monthlyQuery': 1, 'startDate': '2026-10'}, None),
    ('month-same-partial', {'start_date': '2026-10-13', 'end_date': '2026-10-31', 'query_dimension': 1}, {'endDate': '2026-10', 'monthlyQuery': 1, 'startDate': '2026-10'}, None),
    ('query_dimension-0', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'query_dimension': None}, {'endDate': '2026-10-31', 'startDate': '2026-10-01'}, None),
    ('query_dimension-1', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'query_dimension': 0}, {'endDate': '2026-10-31', 'monthlyQuery': 0, 'startDate': '2026-10-01'}, None),
    ('query_dimension-2', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'query_dimension': 1}, {'endDate': '2026-10', 'monthlyQuery': 1, 'startDate': '2026-10'}, None),
    ('query_dimension-3', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'query_dimension': 2}, {'endDate': '2026-10-31', 'monthlyQuery': 2, 'startDate': '2026-10-01'}, None),
    ('query_dimension-4', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'query_dimension': -1}, None, 'InvalidParametersError'),
    ('query_dimension-5', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'query_dimension': True}, {'endDate': '2026-10', 'monthlyQuery': 1, 'startDate': '2026-10'}, None),
    ('query_dimension-6', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'query_dimension': False}, {'endDate': '2026-10-31', 'monthlyQuery': 0, 'startDate': '2026-10-01'}, None),
    ('query_dimension-7', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'query_dimension': 1.0}, {'endDate': '2026-10', 'monthlyQuery': 1, 'startDate': '2026-10'}, None),
    ('query_dimension-8', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'query_dimension': 1.5}, None, 'InvalidParametersError'),
    ('query_dimension-9', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'query_dimension': '0'}, {'endDate': '2026-10-31', 'monthlyQuery': 0, 'startDate': '2026-10-01'}, None),
    ('query_dimension-10', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'query_dimension': ' 1 '}, {'endDate': '2026-10', 'monthlyQuery': 1, 'startDate': '2026-10'}, None),
    ('query_dimension-11', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'query_dimension': 'bad'}, None, 'InvalidParametersError'),
    ('query_dimension-12', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'query_dimension': 10001}, {'endDate': '2026-10-31', 'monthlyQuery': 10001, 'startDate': '2026-10-01'}, None),
    ('query_dimension-13', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'query_dimension': 1000000000000}, {'endDate': '2026-10-31', 'monthlyQuery': 1000000000000, 'startDate': '2026-10-01'}, None),
    ('summarize-0', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'summarize': None}, {'endDate': '2026-10-31', 'startDate': '2026-10-01'}, None),
    ('summarize-1', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'summarize': 0}, {'endDate': '2026-10-31', 'startDate': '2026-10-01', 'summaryEnabled': 0}, None),
    ('summarize-2', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'summarize': 1}, {'endDate': '2026-10-31', 'startDate': '2026-10-01', 'summaryEnabled': 1}, None),
    ('summarize-3', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'summarize': 2}, {'endDate': '2026-10-31', 'startDate': '2026-10-01', 'summaryEnabled': 2}, None),
    ('summarize-4', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'summarize': -1}, None, 'InvalidParametersError'),
    ('summarize-5', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'summarize': True}, {'endDate': '2026-10-31', 'startDate': '2026-10-01', 'summaryEnabled': 1}, None),
    ('summarize-6', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'summarize': False}, {'endDate': '2026-10-31', 'startDate': '2026-10-01', 'summaryEnabled': 0}, None),
    ('summarize-7', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'summarize': 1.0}, {'endDate': '2026-10-31', 'startDate': '2026-10-01', 'summaryEnabled': 1}, None),
    ('summarize-8', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'summarize': 1.5}, None, 'InvalidParametersError'),
    ('summarize-9', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'summarize': '0'}, {'endDate': '2026-10-31', 'startDate': '2026-10-01', 'summaryEnabled': 0}, None),
    ('summarize-10', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'summarize': ' 1 '}, {'endDate': '2026-10-31', 'startDate': '2026-10-01', 'summaryEnabled': 1}, None),
    ('summarize-11', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'summarize': 'bad'}, None, 'InvalidParametersError'),
    ('summarize-12', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'summarize': 10001}, {'endDate': '2026-10-31', 'startDate': '2026-10-01', 'summaryEnabled': 10001}, None),
    ('summarize-13', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'summarize': 1000000000000}, {'endDate': '2026-10-31', 'startDate': '2026-10-01', 'summaryEnabled': 1000000000000}, None),
    ('offset-0', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'offset': None}, {'endDate': '2026-10-31', 'startDate': '2026-10-01'}, None),
    ('offset-1', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'offset': 0}, {'endDate': '2026-10-31', 'offset': 0, 'startDate': '2026-10-01'}, None),
    ('offset-2', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'offset': 1}, {'endDate': '2026-10-31', 'offset': 1, 'startDate': '2026-10-01'}, None),
    ('offset-3', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'offset': 2}, {'endDate': '2026-10-31', 'offset': 2, 'startDate': '2026-10-01'}, None),
    ('offset-4', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'offset': -1}, None, 'InvalidParametersError'),
    ('offset-5', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'offset': True}, {'endDate': '2026-10-31', 'offset': 1, 'startDate': '2026-10-01'}, None),
    ('offset-6', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'offset': False}, {'endDate': '2026-10-31', 'offset': 0, 'startDate': '2026-10-01'}, None),
    ('offset-7', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'offset': 1.0}, {'endDate': '2026-10-31', 'offset': 1, 'startDate': '2026-10-01'}, None),
    ('offset-8', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'offset': 1.5}, None, 'InvalidParametersError'),
    ('offset-9', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'offset': '0'}, {'endDate': '2026-10-31', 'offset': 0, 'startDate': '2026-10-01'}, None),
    ('offset-10', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'offset': ' 1 '}, {'endDate': '2026-10-31', 'offset': 1, 'startDate': '2026-10-01'}, None),
    ('offset-11', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'offset': 'bad'}, None, 'InvalidParametersError'),
    ('offset-12', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'offset': 10001}, {'endDate': '2026-10-31', 'offset': 10001, 'startDate': '2026-10-01'}, None),
    ('offset-13', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'offset': 1000000000000}, {'endDate': '2026-10-31', 'offset': 1000000000000, 'startDate': '2026-10-01'}, None),
    ('length-0', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'length': None}, {'endDate': '2026-10-31', 'startDate': '2026-10-01'}, None),
    ('length-1', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'length': 0}, {'endDate': '2026-10-31', 'length': 0, 'startDate': '2026-10-01'}, None),
    ('length-2', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'length': 1}, {'endDate': '2026-10-31', 'length': 1, 'startDate': '2026-10-01'}, None),
    ('length-3', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'length': 2}, {'endDate': '2026-10-31', 'length': 2, 'startDate': '2026-10-01'}, None),
    ('length-4', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'length': -1}, None, 'InvalidParametersError'),
    ('length-5', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'length': True}, {'endDate': '2026-10-31', 'length': 1, 'startDate': '2026-10-01'}, None),
    ('length-6', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'length': False}, {'endDate': '2026-10-31', 'length': 0, 'startDate': '2026-10-01'}, None),
    ('length-7', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'length': 1.0}, {'endDate': '2026-10-31', 'length': 1, 'startDate': '2026-10-01'}, None),
    ('length-8', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'length': 1.5}, None, 'InvalidParametersError'),
    ('length-9', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'length': '0'}, {'endDate': '2026-10-31', 'length': 0, 'startDate': '2026-10-01'}, None),
    ('length-10', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'length': ' 1 '}, {'endDate': '2026-10-31', 'length': 1, 'startDate': '2026-10-01'}, None),
    ('length-11', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'length': 'bad'}, None, 'InvalidParametersError'),
    ('length-12', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'length': 10001}, {'endDate': '2026-10-31', 'length': 10001, 'startDate': '2026-10-01'}, None),
    ('length-13', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'length': 1000000000000}, {'endDate': '2026-10-31', 'length': 1000000000000, 'startDate': '2026-10-01'}, None),
    ('sids-0', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'sids': None}, {'endDate': '2026-10-31', 'startDate': '2026-10-01'}, None),
    ('sids-1', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'sids': 0}, {'endDate': '2026-10-31', 'sids': [0], 'startDate': '2026-10-01'}, None),
    ('sids-2', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'sids': 10001}, {'endDate': '2026-10-31', 'sids': [10001], 'startDate': '2026-10-01'}, None),
    ('sids-3', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'sids': -1}, None, 'InvalidParametersError'),
    ('sids-4', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'sids': True}, {'endDate': '2026-10-31', 'sids': [True], 'startDate': '2026-10-01'}, None),
    ('sids-5', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'sids': False}, {'endDate': '2026-10-31', 'sids': [False], 'startDate': '2026-10-01'}, None),
    ('sids-6', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'sids': 1.0}, None, 'InvalidParametersError'),
    ('sids-7', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'sids': '10001'}, None, 'InvalidParametersError'),
    ('sids-8', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'sids': []}, None, 'InvalidParametersError'),
    ('sids-9', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'sids': {'python_type': 'tuple', 'items': []}}, None, 'InvalidParametersError'),
    ('sids-10', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'sids': [10001]}, {'endDate': '2026-10-31', 'sids': [10001], 'startDate': '2026-10-01'}, None),
    ('sids-11', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'sids': {'python_type': 'tuple', 'items': [10001, 10002]}}, {'endDate': '2026-10-31', 'sids': [10001, 10002], 'startDate': '2026-10-01'}, None),
    ('sids-12', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'sids': [10001, 10001]}, {'endDate': '2026-10-31', 'sids': [10001, 10001], 'startDate': '2026-10-01'}, None),
    ('sids-13', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'sids': [True, 0]}, {'endDate': '2026-10-31', 'sids': [True, 0], 'startDate': '2026-10-01'}, None),
    ('sids-14', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'sids': [10001, -1]}, None, 'InvalidParametersError'),
    ('sids-15', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'sids': [10001, '10002']}, None, 'InvalidParametersError'),
    ('sids-16', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'sids': [None]}, None, 'InvalidParametersError'),
    ('sids-17', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'sids': {}}, None, 'InvalidParametersError'),
    ('mids-0', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'mids': None}, {'endDate': '2026-10-31', 'startDate': '2026-10-01'}, None),
    ('mids-1', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'mids': 0}, {'endDate': '2026-10-31', 'mids': [0], 'startDate': '2026-10-01'}, None),
    ('mids-2', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'mids': 10001}, {'endDate': '2026-10-31', 'mids': [10001], 'startDate': '2026-10-01'}, None),
    ('mids-3', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'mids': -1}, None, 'InvalidParametersError'),
    ('mids-4', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'mids': True}, {'endDate': '2026-10-31', 'mids': [True], 'startDate': '2026-10-01'}, None),
    ('mids-5', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'mids': False}, {'endDate': '2026-10-31', 'mids': [False], 'startDate': '2026-10-01'}, None),
    ('mids-6', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'mids': 1.0}, None, 'InvalidParametersError'),
    ('mids-7', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'mids': '10001'}, None, 'InvalidParametersError'),
    ('mids-8', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'mids': []}, None, 'InvalidParametersError'),
    ('mids-9', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'mids': {'python_type': 'tuple', 'items': []}}, None, 'InvalidParametersError'),
    ('mids-10', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'mids': [10001]}, {'endDate': '2026-10-31', 'mids': [10001], 'startDate': '2026-10-01'}, None),
    ('mids-11', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'mids': {'python_type': 'tuple', 'items': [10001, 10002]}}, {'endDate': '2026-10-31', 'mids': [10001, 10002], 'startDate': '2026-10-01'}, None),
    ('mids-12', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'mids': [10001, 10001]}, {'endDate': '2026-10-31', 'mids': [10001, 10001], 'startDate': '2026-10-01'}, None),
    ('mids-13', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'mids': [True, 0]}, {'endDate': '2026-10-31', 'mids': [True, 0], 'startDate': '2026-10-01'}, None),
    ('mids-14', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'mids': [10001, -1]}, None, 'InvalidParametersError'),
    ('mids-15', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'mids': [10001, '10002']}, None, 'InvalidParametersError'),
    ('mids-16', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'mids': [None]}, None, 'InvalidParametersError'),
    ('mids-17', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'mids': {}}, None, 'InvalidParametersError'),
    ('transaction_status-0', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'transaction_status': None}, {'endDate': '2026-10-31', 'startDate': '2026-10-01'}, None),
    ('transaction_status-1', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'transaction_status': 'Disbursed'}, {'endDate': '2026-10-31', 'orderStatus': 'Disbursed', 'startDate': '2026-10-01'}, None),
    ('transaction_status-2', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'transaction_status': 'Deferred'}, {'endDate': '2026-10-31', 'orderStatus': 'Deferred', 'startDate': '2026-10-01'}, None),
    ('transaction_status-3', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'transaction_status': 'All'}, {'endDate': '2026-10-31', 'orderStatus': 'All', 'startDate': '2026-10-01'}, None),
    ('transaction_status-4', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'transaction_status': 'DisbursedAndSettled'}, {'endDate': '2026-10-31', 'orderStatus': 'DisbursedAndPreSettled', 'startDate': '2026-10-01'}, None),
    ('transaction_status-5', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'transaction_status': ' DisbursedAndSettled '}, {'endDate': '2026-10-31', 'orderStatus': 'DisbursedAndPreSettled', 'startDate': '2026-10-01'}, None),
    ('transaction_status-6', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'transaction_status': 'DisbursedAndPreSettled'}, {'endDate': '2026-10-31', 'orderStatus': 'DisbursedAndPreSettled', 'startDate': '2026-10-01'}, None),
    ('transaction_status-7', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'transaction_status': 'unknown'}, {'endDate': '2026-10-31', 'orderStatus': 'unknown', 'startDate': '2026-10-01'}, None),
    ('transaction_status-8', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'transaction_status': 'disbursed'}, {'endDate': '2026-10-31', 'orderStatus': 'disbursed', 'startDate': '2026-10-01'}, None),
    ('transaction_status-9', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'transaction_status': ''}, None, 'InvalidParametersError'),
    ('transaction_status-10', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'transaction_status': ' '}, None, 'InvalidParametersError'),
    ('transaction_status-11', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'transaction_status': 1}, None, 'InvalidParametersError'),
    ('transaction_status-12', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'transaction_status': False}, None, 'InvalidParametersError'),
    ('currency_code-0', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'currency_code': None}, {'endDate': '2026-10-31', 'startDate': '2026-10-01'}, None),
    ('currency_code-1', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'currency_code': 'usd'}, {'currencyCode': 'USD', 'endDate': '2026-10-31', 'startDate': '2026-10-01'}, None),
    ('currency_code-2', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'currency_code': ' usd '}, {'currencyCode': 'USD', 'endDate': '2026-10-31', 'startDate': '2026-10-01'}, None),
    ('currency_code-3', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'currency_code': 'USD'}, {'currencyCode': 'USD', 'endDate': '2026-10-31', 'startDate': '2026-10-01'}, None),
    ('currency_code-4', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'currency_code': 'ZZZ'}, {'currencyCode': 'ZZZ', 'endDate': '2026-10-31', 'startDate': '2026-10-01'}, None),
    ('currency_code-5', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'currency_code': 'AB'}, None, 'InvalidParametersError'),
    ('currency_code-6', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'currency_code': 'ABCD'}, None, 'InvalidParametersError'),
    ('currency_code-7', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'currency_code': 'ßaa'}, {'currencyCode': 'SSAA', 'endDate': '2026-10-31', 'startDate': '2026-10-01'}, None),
    ('currency_code-8', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'currency_code': '人民币'}, {'currencyCode': '人民币', 'endDate': '2026-10-31', 'startDate': '2026-10-01'}, None),
    ('currency_code-9', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'currency_code': ''}, None, 'InvalidParametersError'),
    ('currency_code-10', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'currency_code': 0}, None, 'InvalidParametersError'),
    ('currency_code-11', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'currency_code': []}, None, 'InvalidParametersError'),
    ('search_value-0', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'search_value': None}, {'endDate': '2026-10-31', 'startDate': '2026-10-01'}, None),
    ('search_value-1', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'search_value': 'PARENT0001'}, {'endDate': '2026-10-31', 'searchField': 'seller_sku', 'searchValue': ['PARENT0001'], 'startDate': '2026-10-01'}, None),
    ('search_value-2', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'search_value': ' parent0001 '}, {'endDate': '2026-10-31', 'searchField': 'seller_sku', 'searchValue': ['parent0001'], 'startDate': '2026-10-01'}, None),
    ('search_value-3', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'search_value': ''}, None, 'InvalidParametersError'),
    ('search_value-4', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'search_value': ' '}, None, 'InvalidParametersError'),
    ('search_value-5', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'search_value': []}, {'endDate': '2026-10-31', 'searchField': 'seller_sku', 'searchValue': [], 'startDate': '2026-10-01'}, None),
    ('search_value-6', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'search_value': {'python_type': 'tuple', 'items': []}}, {'endDate': '2026-10-31', 'searchField': 'seller_sku', 'searchValue': [], 'startDate': '2026-10-01'}, None),
    ('search_value-7', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'search_value': ['PARENT0001', 'PARENT0001']}, {'endDate': '2026-10-31', 'searchField': 'seller_sku', 'searchValue': ['PARENT0001', 'PARENT0001'], 'startDate': '2026-10-01'}, None),
    ('search_value-8', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'search_value': ['PARENT0001', ' PARENT0002 ']}, {'endDate': '2026-10-31', 'searchField': 'seller_sku', 'searchValue': ['PARENT0001', 'PARENT0002'], 'startDate': '2026-10-01'}, None),
    ('search_value-9', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'search_value': ['PARENT0001', '']}, None, 'InvalidParametersError'),
    ('search_value-10', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'search_value': ['PARENT0001', 1]}, None, 'InvalidParametersError'),
    ('search_value-11', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'search_value': [None]}, None, 'InvalidParametersError'),
    ('search_value-12', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'search_value': 1}, None, 'InvalidParametersError'),
    ('search_value-13', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'search_value': True}, None, 'InvalidParametersError'),
    ('search_value-14', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'search_value': 'PARENT0001,PARENT0002'}, {'endDate': '2026-10-31', 'searchField': 'seller_sku', 'searchValue': ['PARENT0001,PARENT0002'], 'startDate': '2026-10-01'}, None),
    ('search_value-15', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'search_value': {'python_type': 'tuple', 'items': ['PARENT0001']}}, {'endDate': '2026-10-31', 'searchField': 'seller_sku', 'searchValue': ['PARENT0001'], 'startDate': '2026-10-01'}, None),
    ('search_value-16', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'search_value': ['parent0001', 'PARENT0001']}, {'endDate': '2026-10-31', 'searchField': 'seller_sku', 'searchValue': ['parent0001', 'PARENT0001'], 'startDate': '2026-10-01'}, None),
    ('combined-zero-and-search', {'start_date': '2026-10-01', 'end_date': '2026-10-31', 'offset': 0, 'length': 0, 'mids': [0, 1], 'sids': [0, 10001], 'summarize': 0, 'query_dimension': 0, 'currency_code': ' usd ', 'transaction_status': ' DisbursedAndSettled ', 'search_value': ['PARENT0001', 'PARENT0002']}, {'currencyCode': 'USD', 'endDate': '2026-10-31', 'length': 0, 'mids': [0, 1], 'monthlyQuery': 0, 'offset': 0, 'orderStatus': 'DisbursedAndPreSettled', 'searchField': 'seller_sku', 'searchValue': ['PARENT0001', 'PARENT0002'], 'sids': [0, 10001], 'startDate': '2026-10-01', 'summaryEnabled': 0}, None),
]


def decode(
    value: dict[str, object] | int | list[int | str] | str,
) -> dict[str, object] | int | list[int | str] | str:
    if isinstance(value, dict):
        kind = value.get("python_type")
        if kind == "date":
            return datetime.date.fromisoformat(value["iso"])
        if kind == "datetime":
            return datetime.datetime.fromisoformat(value["iso"])
        if kind == "tuple":
            return tuple(decode(item) for item in value["items"])
        return {key: decode(item) for key, item in value.items()}
    if isinstance(value, list):
        return [decode(item) for item in value]
    return value


def response(records: list[dict[str, object]] | None=None, total: int=0) -> dict[str, object]:
    return {"code": 0, "msg": None, "data": {
        "records": [] if records is None else records, "total": total,
        "size": 20, "current": 1, "pages": 1, "orders": [],
        "optimizeCountSql": True, "hitCount": False, "countId": None,
        "maxLimit": None, "searchCount": True,
    }}


@pytest.fixture
def transport(monkeypatch: pytest.MonkeyPatch) -> _Transport:
    calls = []
    state = {"payload": response()}

    def forbidden(*args: object, **kwargs: object) -> NoReturn:
        raise AssertionError("Network forbidden in MSKU synthetic tests")

    for target, name in ((socket.socket, "connect"), (socket.socket, "connect_ex"),
                         (socket, "create_connection"), (socket, "getaddrinfo")):
        monkeypatch.setattr(target, name, forbidden)
    monkeypatch.setattr(utils, "now_ts", lambda: 987654321)

    @asynccontextmanager
    async def request(session: ClientSession, method: str, url: str, **options: object) -> AsyncIterator[SimpleNamespace]:
        calls.append((method, url, deepcopy(options),
                      session._prepare_headers(options.get("headers"))))
        payload = json.dumps(state["payload"]).encode()
        yield SimpleNamespace(status=200, reason="synthetic",
                              read=AsyncMock(return_value=payload))

    monkeypatch.setattr(ClientSession, "request", request)
    return calls, state


def assert_packet(call: _Packet, body: dict[str, object]) -> None:
    method, url, options, headers = call
    assert (method, url) == ("POST", URL)
    assert set(options) == {"params", "json", "headers", "allow_redirects"}
    assert options["allow_redirects"] is False
    assert options["json"] == body
    assert options["headers"] == {"Authorization": "Bearer " + TOKEN}
    assert headers.getall("Authorization") == ["Bearer " + TOKEN]
    assert headers["Content-Type"] == "application/json"
    assert "X-API-VERSION" not in headers
    public = {"app_key": "0" * 16, "timestamp": 987654321}
    sign = utils.generate_sign({**public, **body, "access_token": TOKEN},
                               AES.new(b"0" * 16, AES.MODE_ECB))
    assert options["params"] == {**public, "sign": sign}
    assert "access_token" not in options["params"]
    assert "access_token" not in options["json"]


@pytest.mark.parametrize("label,encoded,expected,rejection", CASES,
                         ids=[case[0] for case in CASES])
def test_msku_frozen_parameter_matrix_through_http_sender(
    transport: _Transport, label: str, encoded: dict[str, object], expected: dict[str, int | list[bool | int | str] | str] | None, rejection: str | None
) -> None:
    calls, _ = transport
    arguments = decode(encoded)
    before = deepcopy(arguments)

    async def run() -> None:
        async with API("0" * 16, "synthetic-msku-secret") as client:
            client._state.access_token = TOKEN
            if rejection is not None:
                error = TypeError if rejection == "TypeError" else errors.InvalidParametersError
                with pytest.raises(error):
                    await client.finance.IncomeStatementMskus(**arguments)
                assert calls == []
            else:
                parsed = await client.finance.IncomeStatementMskus(**arguments)
                assert type(parsed) is schema.IncomeStatementMskus
                assert parsed.data == []
                assert parsed.response_count == parsed.total_count == 0
                assert len(calls) == 1
                assert_packet(calls[0], expected)

    asyncio.run(run())
    assert arguments == before


def test_public_signature_is_async_eleven_arguments_and_no_search_field() -> None:
    method = FinanceAPI.IncomeStatementMskus
    assert inspect.iscoroutinefunction(method)
    parameters = inspect.signature(method).parameters
    assert list(parameters) == [
        "self", "start_date", "end_date", "query_dimension", "mids", "sids",
        "transaction_status", "summarize", "currency_code", "search_value",
        "offset", "length",
    ]
    for name in list(parameters)[3:]:
        assert parameters[name].kind is inspect.Parameter.KEYWORD_ONLY
        assert parameters[name].default is None


@pytest.mark.parametrize("patch", [
    {"length": 0}, {"length": 10001}, {"query_dimension": 2},
    {"start_date": "2026-11-01"}, {"end_date": "2026-11-02"},
    {"query_dimension": 1, "end_date": "2026-11-01"},
])
def test_server_rejection_is_sent_once_and_not_locally_reinterpreted(
    transport: _Transport,
    patch: dict[str, int | str],
) -> None:
    # These parameter shapes reached the MSKU server in the recorded study.
    # This synthetic response verifies exception handling, not provider behavior.
    calls, state = transport
    state["payload"] = {"code": 1, "msg": "synthetic rejected input", "data": None}

    async def run() -> None:
        async with API("0" * 16, "synthetic-msku-secret") as client:
            client._state.access_token = TOKEN
            with pytest.raises(errors.UnknownRequestError):
                await client.finance.IncomeStatementMskus(**{**BASE, **patch})
            assert len(calls) == 1
            assert calls[0][:2] == ("POST", URL)

    asyncio.run(run())


def test_nonempty_response_and_explicit_offset_have_no_automatic_pagination(
    transport: _Transport,
) -> None:
    calls, state = transport
    row = {field.validation_alias or field.alias or name: deepcopy(field.examples[0])
           for name, field in schema.IncomeStatement.model_fields.items()}
    row.update(exchangeRate=1.0, cgPriceDetails=None, cgTransportCostsDetails=None,
               cgOtherCostsDetails=None, id="synthetic-record", sid=10001,
               storeName="示例店铺", country="美国", countryCode="US",
               asin="A0AAA0AAAA", parentAsin="A0AAA0AAAA", msku="MSKU0001",
               localSku=None, localName=None, model=None, categoryName=None,
               brandName=None, itemName=None, smallImageUrl=None,
               productDeveloperRealname=None, principalRealname="白小白,黑小黑",
               listingTagIds="10001,10002")
    state["payload"] = response([row], total=31)

    async def run() -> None:
        async with API("0" * 16, "synthetic-msku-secret") as client:
            client._state.access_token = TOKEN
            for offset in (0, 1, 20):
                before = len(calls)
                parsed = await client.finance.IncomeStatementMskus(
                    **BASE, offset=offset, length=20
                )
                assert len(calls) == before + 1
                assert parsed.response_count == len(parsed.data) == 1
                assert parsed.total_count == 31
                assert len(parsed.data[0].model_dump()) == 216
                assert parsed.data[0].operator_names == ["白小白", "黑小黑"]
                assert parsed.data[0].tag_ids == [10001, 10002]
                assert parsed.model_dump() == json.loads(parsed.model_dump_json())
                assert_packet(calls[-1], {"startDate": "2026-10-01",
                              "endDate": "2026-10-31", "offset": offset,
                              "length": 20})

    asyncio.run(run())

# -*- coding: UTF-8 -*-
# @Time : 2023/9/27 17:58 
# @Author : 刘洪波
import requests
import aiohttp
import aiofiles
import asyncio
import logging
from pathlib import Path
from typing import Optional, Tuple
from tqdm import tqdm
from tqdm.asyncio import tqdm as tqdm_async
from requests.adapters import HTTPAdapter
from bigtools.file_tools import get_file_size
from bigtools.default_data import headers as df_headers


def get_requests_session(max_retries: int = 3):
    """
    使用requests Session，使抓取数据的时候可以重试
    # 默认设置重试次数为3次
    """
    session = requests.Session()
    session.mount('http://', HTTPAdapter(max_retries=max_retries))
    session.mount('https://', HTTPAdapter(max_retries=max_retries))
    return session


def _log_download_message(logger: logging.Logger = None, level: str = "info", message: str = ""):
    if logger:
        getattr(logger, level)(message)
    else:
        print(message)


def _prepare_headers(headers: Optional[dict] = None, range_start: Optional[int] = None) -> dict:
    request_headers = dict(df_headers if headers is None else headers)
    request_headers = {k: v for k, v in request_headers.items() if k.lower() != "range"}
    if range_start is not None and range_start > 0:
        request_headers["Range"] = f"bytes={range_start}-"
    return request_headers


def _parse_content_range(content_range: Optional[str]) -> Tuple[Optional[int], Optional[int], Optional[int]]:
    if not content_range:
        return None, None, None
    try:
        unit, range_info = content_range.strip().split(" ", 1)
        if unit.lower() != "bytes":
            return None, None, None
        range_part, total_part = range_info.split("/", 1)
        total = None if total_part == "*" else int(total_part)
        if range_part == "*":
            return None, None, total
        start_part, end_part = range_part.split("-", 1)
        return int(start_part), int(end_part), total
    except (AttributeError, ValueError):
        return None, None, None


def _get_content_length(headers) -> int:
    try:
        return int(headers.get("content-length") or headers.get("Content-Length") or 0)
    except (TypeError, ValueError):
        return 0


def _get_download_total(response_headers, initial: int = 0) -> int:
    _, _, content_range_total = _parse_content_range(response_headers.get("Content-Range"))
    if content_range_total is not None:
        return content_range_total
    content_length = _get_content_length(response_headers)
    return initial + content_length if initial else content_length


def _validate_download_size(file_path: str, total: int):
    if total <= 0:
        return
    file_size = get_file_size(file_path)
    if file_size != total:
        raise OSError(f"下载文件大小不匹配: expected={total}, actual={file_size}, file={file_path}")


def save_stream_data(response, total: int, file_path: str, initial: int = 0):
    """
    保存响应数据
    :param response: 请求响应
    :param total: 数据大小
    :param file_path: 保存的数据路径
    :param initial: 进度条初始化大小
    :return:
    """
    Path(file_path).parent.mkdir(parents=True, exist_ok=True)
    file_op = 'ab' if initial else 'wb'
    with open(file_path, file_op) as file, tqdm(
        desc=file_path,
        total=total,
        initial=initial,
        unit='iB',
        unit_scale=True,
        unit_divisor=1024,
    ) as bar:
        for data in response.iter_content(chunk_size=1024):
            if not data:
                continue
            size = file.write(data)
            bar.update(size)
    _validate_download_size(file_path, total)


# 下载数据
def download_stream_data(url: str, file_path: str, headers: Optional[dict] = None, read_timeout: int = 15,
             resume: bool = True, max_retries: int = 3, logger: logging.Logger = None):
    """
    下载流式传输的文件，比如：压缩包、音频、视频等等
    :param url: 文件下载链接
    :param file_path: 文件保存路径
    :param headers: 请求头
    :param read_timeout:
    :param resume: 是否断点续传，默认进行断点续传。值为True进行断点续传；值为False从头开始下载，不进行断点续传。
    :param max_retries: 最大重试次数，网络不好时增大 max_retries
    :param logger: 日志收集器
    :return:
    """
    requests_session = get_requests_session(max_retries)
    attempts = max(1, max_retries)

    def download_full():
        request_headers = _prepare_headers(headers)
        with requests_session.get(url, headers=request_headers, stream=True, timeout=(read_timeout, 5)) as response:
            response.raise_for_status()
            total = _get_download_total(response.headers)
            save_stream_data(response, total, file_path)

    def download_resume(file_size: int) -> bool:
        request_headers = _prepare_headers(headers, range_start=file_size)
        with requests_session.get(url, headers=request_headers, stream=True, timeout=(read_timeout, 5)) as response:
            if response.status_code == requests.codes.partial_content:
                range_start, _, content_range_total = _parse_content_range(response.headers.get("Content-Range"))
                if range_start != file_size:
                    _log_download_message(
                        logger,
                        "warning",
                        f"断点续传响应范围不匹配，将重新下载: expected={file_size}, actual={range_start}, file={file_path}"
                    )
                    return False
                if content_range_total is not None and file_size >= content_range_total:
                    _log_download_message(logger, "info", f"{file_path} already complete")
                    return True
                total = _get_download_total(response.headers, file_size)
                save_stream_data(response, total, file_path, file_size)
                return True

            if response.status_code == requests.codes.ok:
                _log_download_message(logger, "warning", f"服务器不支持断点续传，将重新完整下载: {file_path}")
                total = _get_download_total(response.headers)
                save_stream_data(response, total, file_path)
                return True

            if response.status_code == requests.codes.requested_range_not_satisfiable:
                _, _, content_range_total = _parse_content_range(response.headers.get("Content-Range"))
                if content_range_total is not None and file_size == content_range_total:
                    _log_download_message(logger, "info", f"{file_path} already complete")
                    return True
                _log_download_message(logger, "warning", f"本地文件大小与远端不匹配，将重新下载: {file_path}")
                return False

            response.raise_for_status()
        return False

    try:
        for attempt in range(1, attempts + 1):
            try:
                file_size = get_file_size(file_path) if resume else 0
                if resume and file_size > 0:
                    if not download_resume(file_size):
                        download_full()
                else:
                    download_full()
                return
            except (requests.RequestException, OSError) as e:
                _log_download_message(logger, "warning", f"下载失败({attempt}/{attempts}) {e}")
                if attempt == attempts:
                    return
    finally:
        requests_session.close()


async def save_stream_data_async(response: aiohttp.ClientResponse, total: int, file_path: str, initial: int = 0):
    """
    异步保存响应数据
    :param response: aiohttp ClientResponse
    :param total: 数据大小
    :param file_path: 保存路径
    :param initial: 初始进度
    """
    Path(file_path).parent.mkdir(parents=True, exist_ok=True)
    file_op = "ab" if initial else "wb"
    bar = tqdm_async(
        desc=file_path,
        total=total,
        initial=initial,
        unit="iB",
        unit_scale=True,
        unit_divisor=1024,
    )

    try:
        async with aiofiles.open(file_path, file_op) as file:
            async for chunk in response.content.iter_chunked(1024):
                if not chunk:
                    continue
                await file.write(chunk)
                bar.update(len(chunk))
    finally:
        bar.close()  # 下载完成关闭进度条
    _validate_download_size(file_path, total)


async def download_stream_data_async(
    url: str,
    file_path: str,
    headers: Optional[dict] = None,
    read_timeout: int = 15,
    resume: bool = True,
    max_retries: int = 3,
    logger: logging.Logger = None
):
    """
    异步下载流式传输的文件，比如：压缩包、音频、视频等等
    :param url: 文件下载链接
    :param file_path: 文件保存路径
    :param headers: 请求头
    :param read_timeout:
    :param resume: 是否断点续传，默认进行断点续传。值为True进行断点续传；值为False从头开始下载，不进行断点续传。
    :param max_retries: 最大重试次数，网络不好时增大 max_retries
    :param logger: 日志收集器
    :return:
    """
    timeout = aiohttp.ClientTimeout(total=None, sock_read=read_timeout)
    attempts = max(1, max_retries)

    async def download_full(session: aiohttp.ClientSession):
        request_headers = _prepare_headers(headers)
        async with session.get(url, headers=request_headers) as response:
            response.raise_for_status()
            total = _get_download_total(response.headers)
            await save_stream_data_async(response, total, file_path)

    async def download_resume(session: aiohttp.ClientSession, file_size: int) -> bool:
        request_headers = _prepare_headers(headers, range_start=file_size)
        async with session.get(url, headers=request_headers) as response:
            if response.status == 206:
                range_start, _, content_range_total = _parse_content_range(response.headers.get("Content-Range"))
                if range_start != file_size:
                    _log_download_message(
                        logger,
                        "warning",
                        f"断点续传响应范围不匹配，将重新下载: expected={file_size}, actual={range_start}, file={file_path}"
                    )
                    return False
                if content_range_total is not None and file_size >= content_range_total:
                    _log_download_message(logger, "info", f"{file_path} already complete")
                    return True
                total = _get_download_total(response.headers, file_size)
                await save_stream_data_async(response, total, file_path, file_size)
                return True

            if response.status == 200:
                _log_download_message(logger, "warning", f"服务器不支持断点续传，将重新完整下载: {file_path}")
                total = _get_download_total(response.headers)
                await save_stream_data_async(response, total, file_path)
                return True

            if response.status == 416:
                _, _, content_range_total = _parse_content_range(response.headers.get("Content-Range"))
                if content_range_total is not None and file_size == content_range_total:
                    _log_download_message(logger, "info", f"{file_path} already complete")
                    return True
                _log_download_message(logger, "warning", f"本地文件大小与远端不匹配，将重新下载: {file_path}")
                return False

            response.raise_for_status()
        return False

    for attempt in range(1, attempts + 1):
        try:
            async with aiohttp.ClientSession(timeout=timeout) as session:
                file_size = get_file_size(file_path) if resume else 0
                if resume and file_size > 0:
                    if not await download_resume(session, file_size):
                        await download_full(session)
                else:
                    await download_full(session)
            return
        except Exception as e:
            _log_download_message(logger, "warning", f"下载失败({attempt}/{attempts}) {e}")
            if attempt == attempts:
                return
            await asyncio.sleep(2 ** attempt)  # 指数退避重试

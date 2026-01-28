#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
mini-game 工具模块
包含网络请求、cookie管理、配置读写等工具函数
"""
import json
import os
import requests
from mini_config import DEFAULT_HEADERS, CONFIG_FILE


def save_config(cookie):
    """保存配置到文件
    
    Args:
        cookie: 用户cookie字符串
    """
    config = {
        "cookie": cookie
    }
    try:
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(config, f, ensure_ascii=False, indent=2)
        print(f"[配置] ✅ 配置已保存到 {CONFIG_FILE}")
    except Exception as e:
        print(f"[配置] ❌ 保存配置失败: {e}")


def load_config():
    """从文件加载配置
    
    Returns:
        str: cookie字符串，如果不存在返回空字符串
    """
    try:
        if os.path.exists(CONFIG_FILE):
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                config = json.load(f)
            cookie = config.get("cookie", "")
            if cookie:
                print(f"[配置] ✅ 从 {CONFIG_FILE} 加载配置成功")
            return cookie
    except Exception as e:
        print(f"[配置] ⚠️ 加载配置失败: {e}")
    return ""


def get_cookie_from_user():
    """获取用户输入的cookie
    
    Returns:
        str: cookie字符串
    """
    print("\n" + "="*60)
    print("请输入您的 Cookie:")
    print("="*60)
    cookie = input("Cookie: ").strip()
    return cookie


def validate_and_get_cookie():
    """验证并获取cookie
    
    首先尝试从配置文件加载，如果不存在或用户选择更新，则要求用户输入
    
    Returns:
        str: 验证通过的cookie字符串
    """
    # 尝试从配置文件加载
    saved_cookie = load_config()
    
    if saved_cookie:
        print(f"\n[Cookie] 检测到已保存的 Cookie")
        print(f"[Cookie] Cookie 预览: {saved_cookie[:50]}...")
        use_saved = input("\n是否使用已保存的 Cookie? (y/n, 默认y): ").strip().lower()
        
        if use_saved in ['', 'y', 'yes']:
            return saved_cookie
    
    # 获取新的cookie
    cookie = get_cookie_from_user()
    
    if not cookie:
        print("[Cookie] ❌ Cookie 不能为空")
        return None
    
    # 保存cookie
    save_cookie = input("\n是否保存 Cookie 供下次使用? (y/n, 默认y): ").strip().lower()
    if save_cookie in ['', 'y', 'yes']:
        save_config(cookie)
    
    return cookie


def make_request(url, cookie, method="GET", json_data=None):
    """发送HTTP请求
    
    Args:
        url: 请求URL
        cookie: cookie字符串
        method: 请求方法 (GET/POST)
        json_data: JSON数据（用于POST请求）
    
    Returns:
        dict: 响应的JSON数据，如果失败返回None
    """
    headers = DEFAULT_HEADERS.copy()
    headers["Cookie"] = cookie
    
    try:
        if method.upper() == "GET":
            response = requests.get(url, headers=headers, timeout=10)
        elif method.upper() == "POST":
            response = requests.post(url, headers=headers, json=json_data, timeout=10)
        else:
            print(f"[请求] ❌ 不支持的请求方法: {method}")
            return None
        
        # 检查HTTP状态码
        if response.status_code != 200:
            print(f"[请求] ❌ HTTP错误: {response.status_code}")
            print(f"[请求] 响应内容: {response.text[:200]}")
            return None
        
        # 解析JSON
        data = response.json()
        return data
        
    except requests.exceptions.RequestException as e:
        print(f"[请求] ❌ 网络请求失败: {e}")
        return None
    except json.JSONDecodeError as e:
        print(f"[请求] ❌ JSON解析失败: {e}")
        print(f"[请求] 响应内容: {response.text[:200]}")
        return None
    except Exception as e:
        print(f"[请求] ❌ 未知错误: {e}")
        return None


def print_json(data, title="数据"):
    """美化打印JSON数据
    
    Args:
        data: 要打印的数据
        title: 标题
    """
    print(f"\n{'='*60}")
    print(f"{title}:")
    print('='*60)
    print(json.dumps(data, ensure_ascii=False, indent=2))
    print('='*60)

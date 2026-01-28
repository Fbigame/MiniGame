#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
mini-game WebSocket客户端模块
基于Pomelo协议的WebSocket连接和通信
"""
import json
import threading
import time
import websocket
import struct
import requests
from mini_game_logic import GameAI
from mini_game_data import get_game_data


# Pomelo包类型常量
PKG_HANDSHAKE = 0x01
PKG_HEARTBEAT = 0x02
PKG_HANDSHAKE_ACK = 0x03
PKG_DATA = 0x04
PKG_KICK = 0x05


def make_pkg(pkg_type: int, body: bytes = b"") -> bytes:
    """构造Pomelo数据包
    
    Args:
        pkg_type: 包类型
        body: 包体数据
        
    Returns:
        bytes: 完整的数据包
    """
    if body is None:
        body = b""
    length = len(body)
    if length >= (1 << 24):
        raise ValueError("body too long")
    header = bytes([pkg_type]) + length.to_bytes(3, "big")
    return header + body


def parse_pkgs_from_buffer(buf: bytes):
    """从缓冲区解析数据包
    
    Args:
        buf: 缓冲区字节数据
        
    Returns:
        tuple: (解析出的包列表, 剩余缓冲区)
    """
    i = 0
    out = []
    while i + 4 <= len(buf):
        pkg_type = buf[i]
        length = int.from_bytes(buf[i+1:i+4], "big")
        if i + 4 + length > len(buf):
            break
        body = buf[i+4:i+4+length]
        out.append((pkg_type, body, 4 + length))
        i += 4 + length
    return out, buf[i:]


def format_pkg_hex(pkg: bytes, preview_len: int = 8) -> str:
    """格式化数据包为易读的hex字符串
    
    Args:
        pkg: 完整数据包（包括包类型、长度、body）
        preview_len: 预览长度（包括header），默认8字节
        
    Returns:
        str: 格式化的hex字符串，如 "01 000031 7b227379"
    """
    if len(pkg) < 4:
        return pkg.hex()
    
    # 包类型(1字节) 空格 长度(3字节) 空格 body前N字节
    pkg_type = f"{pkg[0]:02x}"
    length = pkg[1:4].hex()
    body_preview = pkg[4:preview_len].hex() if len(pkg) > 4 else ""
    
    return f"{pkg_type} {length} {body_preview}".strip()


def encode_varint(value: int) -> bytes:
    """编码varint格式的整数
    
    Args:
        value: 要编码的整数
        
    Returns:
        bytes: varint编码后的字节
    """
    result = bytearray()
    while value >= 128:
        result.append((value & 0x7F) | 0x80)
        value >>= 7
    result.append(value & 0x7F)
    return bytes(result)


def decode_varint(data: bytes) -> tuple:
    """解码varint格式的整数
    
    Args:
        data: 包含varint的字节数据
        
    Returns:
        tuple: (value, bytes_consumed)
    """
    value = 0
    shift = 0
    for i, byte in enumerate(data):
        value |= (byte & 0x7F) << shift
        if not (byte & 0x80):
            return value, i + 1
        shift += 7
    return value, len(data)


class MiniGameWebSocket:
    """mini-game WebSocket客户端"""
    
    def __init__(self, host, port, token, role_id, battle_info=None):
        """初始化WebSocket客户端
        
        Args:
            host: 服务器地址
            port: 服务器端口
            token: 认证token
            role_id: 角色ID
            battle_info: 对战信息（完整的battle info数据）
        """
        # 构建WebSocket URL
        if port == 443:
            self.ws_url = f"wss://{host}"
        else:
            self.ws_url = f"ws://{host}:{port}"
        
        self.token = token
        self.role_id = role_id
        self.battle_info = battle_info or {}
        
        # WebSocket相关
        self.ws = None
        self.thread = None
        self.recv_buf = b""
        self.stop_flag = False
        self.kicked_by_server = False  # 标记是否被服务器KICK
        
        # 握手相关
        self.handshake_completed = False
        self.first_handshake_ack_received = False  # 标记是否已收到第一次握手确认
        self.handshake_user = {
            "token": token,
            "roleId": role_id
        }
        
        # 心跳相关
        self.heartbeat_interval = 0
        self.heartbeat_timer = None
        
        # 路由字典
        self.route_dict = {}
        self.route_id_to_name = {}
        
        # 游戏状态
        self.game_started = False
        self.current_status = 0  # 当前游戏状态
        self.room_id = None  # 房间ID
        self.request_id = 0  # 请求ID计数器
        
        # 游戏数据
        self.game_state = {
            # 基础信息
            'monster': None,      # 怪物信息（完整）
            'hero': None,         # 英雄信息（完整）
            'state': 0,           # 游戏状态
            'patterns': {},       # 牌型信息
            'preCards': [],       # 预设卡牌
            'guide': 0,           # 引导标志
            
            # 战斗数据
            'hand_cards': [],     # 手牌
            'deck': [],           # 完整牌库（所有卡牌）
            'deck_count': 0,      # 剩余牌堆数量
            'max_deck_count': 0,  # 最大牌堆数量
            'current_round': 0,   # 当前回合
            
            # 策略分析
            'deck_race_stats': {},  # 牌库种族统计 {race: count}
            'preferred_race': None, # 优先种族（数量最多的）
            
            # 历史记录
            'actions_history': [], # 所有actions历史
        }
        
        # 保存完整牌库（从battle_info中获取）并分析组成
        if battle_info:
            deck = battle_info.get('deck', [])
            if deck:
                self.game_state['deck'] = deck
                # 调用统一的牌库分析函数
                from mini_game_data import analyze_deck_composition
                deck_analysis = analyze_deck_composition(deck)
                self.game_state['deck_analysis'] = deck_analysis
                # 保留旧字段以兼容
                self.game_state['deck_race_stats'] = deck_analysis.get('race_stats', {})
                self.game_state['preferred_race'] = deck_analysis.get('preferred_race')
                print(f"[ws] 📚 已加载完整牌库: {len(deck)}张牌")
        
        # 游戏AI
        self.game_ai = GameAI()
        self.game_data = get_game_data()
        
        # print(f"[ws] 初始化WebSocket客户端")
        # print(f"[ws] URL: {self.ws_url}")
        # print(f"[ws] Token: {token[:50]}...")
        # print(f"[ws] RoleID: {role_id}")
    
    def connect(self):
        """连接到WebSocket服务器"""
        extra_headers = {
            "User-Agent": "Hearthstone",
            "Origin": "https://webapi.blizzard.cn"
        }
        
        header_lines = [f"{k}: {v}" for k, v in extra_headers.items()]
        print(f"\n[ws] 正在连接到 {self.ws_url}...")
        
        self.ws = websocket.WebSocketApp(
            self.ws_url,
            header=header_lines,
            on_open=self._on_open,
            on_message=self._on_message,
            on_close=self._on_close,
            on_error=self._on_error,
        )
        
        # 使用ping_interval让run_forever可以响应中断
        self.thread = threading.Thread(
            target=self.ws.run_forever,
            kwargs={"ping_interval": 30, "ping_timeout": 10}
        )
        self.thread.daemon = True
        self.thread.start()
        time.sleep(0.5)
            
    def _on_open(self, ws):
        """WebSocket连接打开回调"""
        print("\n[ws] 🔗 连接已建立")
        
        # 构造握手数据（只包含sys，不包含user）
        handshake_data = {
            "sys": {
                "type": "js-websocket",
                "version": "0.0.5"
            }
        }
        
        body = json.dumps(handshake_data, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
        pkg = make_pkg(PKG_HANDSHAKE, body)
        
        # print(f"[send] 📤 HANDSHAKE 包 [hex: {format_pkg_hex(pkg)}] (type={PKG_HANDSHAKE}, len={len(pkg)} bytes)")
        ws.send(pkg, opcode=websocket.ABNF.OPCODE_BINARY)
    
    def _on_message(self, ws, message):
        """WebSocket消息接收回调"""
        if isinstance(message, str):
            print(f"[ws] 📨 TEXT: {message}")
            return
        
        # 将消息追加到接收缓冲区
        self.recv_buf += message
        
        # 解析数据包
        pkgs, self.recv_buf = parse_pkgs_from_buffer(self.recv_buf)
        
        for pkg_type, body, _ in pkgs:
            self._handle_pkg(pkg_type, body)
    
    def _on_close(self, ws, close_status_code, close_msg):
        """WebSocket连接关闭回调"""
        print(f"\n[ws] 🔌 连接已关闭 (code={close_status_code}, msg={close_msg})")
        self.stop_flag = True
        if self.heartbeat_timer:
            self.heartbeat_timer.cancel()
    
    def _on_error(self, ws, error):
        """WebSocket错误回调"""
        print(f"[ws] ❌ 错误: {error}")
    
    def _handle_pkg(self, pkg_type, body_bytes):
        """处理接收到的数据包"""
        pkg_type_name = {
            PKG_HANDSHAKE: "HANDSHAKE",
            PKG_HEARTBEAT: "HEARTBEAT",
            PKG_HANDSHAKE_ACK: "HANDSHAKE_ACK",
            PKG_DATA: "DATA",
            PKG_KICK: "KICK"
        }.get(pkg_type, f"UNKNOWN({pkg_type})")
        
        # 构造完整包用于显示hex（包类型 + 长度 + body前4字节）
        # full_pkg_preview = bytes([pkg_type]) + len(body_bytes).to_bytes(3, "big") + body_bytes[:4]
        # print(f"\n[recv] 📨 {pkg_type_name} 包 [hex: {format_pkg_hex(full_pkg_preview)}] (type={pkg_type}, len={len(body_bytes)} bytes)")
        
        if pkg_type == PKG_HANDSHAKE:
            self._handle_handshake(body_bytes)
        elif pkg_type == PKG_HANDSHAKE_ACK:
            self._handle_handshake_ack(body_bytes)
        elif pkg_type == PKG_HEARTBEAT:
            self._handle_heartbeat(body_bytes)
        elif pkg_type == PKG_DATA:
            self._handle_data(body_bytes)
        elif pkg_type == PKG_KICK:
            print("[recv] ⚠️ 收到KICK包，服务器主动断开连接")
            print("[ws] 🛑 检测到KICK包，停止所有操作...")
            self.kicked_by_server = True  # 标记为服务器KICK
            self.stop_flag = True
            if self.ws:
                self.ws.close()
        else:
            print(f"[recv] ⚠️ 未知包类型: {pkg_type}")
    
    def _handle_handshake(self, body_bytes):
        """处理握手响应包"""
        try:
            text = body_bytes.decode("utf-8")
            parsed_json = json.loads(text)
            
            if isinstance(parsed_json, dict) and "sys" in parsed_json:
                sys_info = parsed_json.get("sys", {})
                
                # 保存路由字典
                if "dict" in sys_info:
                    # print("\n[protocol] 📋 协议路由字典:")
                    self.route_dict = sys_info["dict"]
                    self.route_id_to_name = {v: k for k, v in self.route_dict.items()}
                    
                    # for route, route_id in sorted(self.route_dict.items(), key=lambda x: x[1]):
                    #     print(f"  {route_id}: {route}")
                
                # 获取心跳间隔
                if "heartbeat" in sys_info:
                    heartbeat_seconds = sys_info["heartbeat"]
                    self.heartbeat_interval = heartbeat_seconds
                    # print(f"\n[heartbeat] ❤️ 心跳间隔: {heartbeat_seconds}秒")
                    
                    # 发送02作为第一次心跳（握手后的初始心跳）
                    initial_heartbeat_pkg = make_pkg(PKG_HEARTBEAT, b"")
                    # print(f"[send] 📤 初始心跳包 [hex: {format_pkg_hex(initial_heartbeat_pkg)}] (type={PKG_HEARTBEAT})")
                    self.ws.send(initial_heartbeat_pkg, opcode=websocket.ABNF.OPCODE_BINARY)
                    
        except Exception as e:
            print(f"[handshake] ❌ 握手包解析失败: {e}")
    
    def _handle_handshake_ack(self, body_bytes):
        """处理握手确认包"""
        # 只在第一次收到握手确认时处理
        if self.first_handshake_ack_received:
            # print("[ws] 收到心跳响应包 (03)")
            return
        
        # print("[ws] ✅ 首次收到握手确认包，握手完成！\n")
        
        # 标记已收到第一次握手确认
        self.first_handshake_ack_received = True
        self.handshake_completed = True
        
        # 启动定期心跳（使用03）
        if self.heartbeat_interval > 0:
            self._start_heartbeat(self.heartbeat_interval)
        
        # 延迟启动游戏序列
        threading.Timer(0.5, self._start_game_sequence).start()
    
    def _handle_heartbeat(self, body_bytes):
        """处理心跳响应包"""
        # 心跳包通常为空，不需要特殊处理
        pass
    
    def _parse_pomelo_message(self, body_bytes):
        """解析Pomelo消息格式
        
        Returns:
            dict: {
                'msg_type': int,  # 0=REQUEST, 1=NOTIFY, 2=RESPONSE, 3=PUSH
                'msg_id': int or None,    # messageId (REQUEST/RESPONSE有，NOTIFY/PUSH没有)
                'route_id': int or None,
                'route_name': str or None,
                'json_data': bytes
            }
        """
        if len(body_bytes) < 1:
            return None
        
        # 解析flags: type << 1 | compressRoute
        flags = body_bytes[0]
        msg_type = flags >> 1
        compress_route = bool(flags & 0x01)
        
        offset = 1
        msg_id = None
        
        # 只有REQUEST(0)和RESPONSE(2)有messageId
        # NOTIFY(1)和PUSH(3)没有messageId
        if msg_type in (0, 2):  # REQUEST or RESPONSE
            if len(body_bytes) > offset:
                try:
                    msg_id, bytes_consumed = decode_varint(body_bytes[offset:])
                    offset += bytes_consumed
                except Exception as e:
                    print(f"[parse] ⚠️ varint解码失败: {e}")
        
        route_id = None
        route_name = None
        
        # REQUEST(0), NOTIFY(1), PUSH(3) 有路由信息
        # RESPONSE(2) 没有路由信息
        if msg_type != 2:  # 不是RESPONSE
            if compress_route:
                # 解析2字节压缩路由ID (大端)
                if len(body_bytes) >= offset + 2:
                    route_id = (body_bytes[offset] << 8) | body_bytes[offset + 1]
                    route_name = self.route_id_to_name.get(route_id, f"unknown:{route_id}")
                    offset += 2
            else:
                # 解析非压缩路由字符串
                if len(body_bytes) > offset:
                    route_len = body_bytes[offset]
                    offset += 1
                    if len(body_bytes) >= offset + route_len:
                        route_name = body_bytes[offset:offset + route_len].decode('utf-8')
                        offset += route_len
        
        # 剩余部分是JSON数据
        json_data = body_bytes[offset:]
        
        return {
            'msg_type': msg_type,
            'msg_id': msg_id,
            'route_id': route_id,
            'route_name': route_name,
            'json_data': json_data
        }
    
    def _handle_data(self, body_bytes):
        """处理数据包，根据状态变化驱动游戏流程"""
        if len(body_bytes) < 1:
            print("[recv] ⚠️ DATA包为空")
            return
        
        try:
            # 解析Pomelo消息
            parsed = self._parse_pomelo_message(body_bytes)
            if not parsed:
                print("[recv] ⚠️ 消息解析失败")
                return
            
            msg_type_names = {0: 'REQUEST', 1: 'NOTIFY', 2: 'RESPONSE', 3: 'PUSH'}
            msg_type_name = msg_type_names.get(parsed['msg_type'], f"UNKNOWN({parsed['msg_type']})")
            
            # 打印消息类型和路由信息
            # if parsed['route_name']:
            #     print(f"[recv] 📋 {msg_type_name} msg_id={parsed['msg_id']} route={parsed['route_name']}")
            # else:
            #     print(f"[recv] 📋 {msg_type_name} msg_id={parsed['msg_id']}")
            
            # 解析JSON数据
            json_data = parsed['json_data']
            
            try:
                json_str = json_data.decode('utf-8')
                parsed_json = json.loads(json_str)
                
                # 打印收到的数据
                # print(f"\n[recv] 📦 收到数据:")
                # print(json.dumps(parsed_json, indent=2, ensure_ascii=False))
                
                # 处理响应
                self._process_response(parsed_json)
                
            except json.JSONDecodeError as e:
                print(f"[recv] ❌ JSON解析失败: {e}")
                print(f"[recv] 原始数据 (hex): {body_bytes.hex()}")
                print(f"[recv] json_data长度={len(json_data)}")
                if len(json_data) > 0:
                    print(f"[recv] json_data前50字节: {json_data[:50]}")
            except UnicodeDecodeError as e:
                print(f"[recv] ❌ UTF-8解码失败: {e}")
                print(f"[recv] 原始数据 (hex): {body_bytes.hex()}")
                
        except Exception as e:
            print(f"[recv] ⚠️ 数据包解析错误: {e}")
            import traceback
            traceback.print_exc()
    
    def _process_response(self, data):
        """处理响应数据，根据内容决定下一步动作"""
        # 检查是否有状态变化
        if "originStatus" in data and "currentStatus" in data:
            origin_status = data.get("originStatus")
            current_status = data.get("currentStatus")
            
            # print(f"\n[game] 🔄 状态变化: {origin_status} -> {current_status}")
            self.current_status = current_status
            
            # 根据状态决定下一步
            self._handle_status_change(origin_status, current_status)
            return
        
        # 检查是否是成功响应
        if "code" in data:
            code = data.get("code")
            if code == 200:
                response_data = data.get("data", {})
                
                # 处理特定类型的响应
                if "isOk" in response_data:
                    # print(f"[game] ✅ entry请求成功")
                    # entry请求成功后，直接发送startMatch
                    threading.Timer(0.3, self._send_start_match).start()
                    return
                elif "isOK" in response_data:
                    # print(f"[game] ✅ startMatch请求成功")
                    return
                
                # 处理battle.battleHandler.operate的响应
                elif "type" in response_data:
                    op_type = response_data.get("type")
                    op_code = response_data.get("code", -1)
                    
                    if op_type == "init":
                        print(f"[game] ✅ init请求成功 (code={op_code})")
                        # 保存完整的init数据
                        init_data = response_data.get("data", {})
                        
                        # 保存怪物信息（完整）
                        if "monster" in init_data:
                            self.game_state['monster'] = init_data["monster"]
                        
                        # 保存英雄信息（完整）
                        if "hero" in init_data:
                            self.game_state['hero'] = init_data["hero"]
                        
                        # 保存游戏状态
                        if "state" in init_data:
                            self.game_state['state'] = init_data["state"]
                        
                        # 保存牌型信息
                        if "patterns" in init_data:
                            self.game_state['patterns'] = init_data["patterns"]
                        
                        # 保存预设卡牌
                        if "preCards" in init_data:
                            self.game_state['preCards'] = init_data["preCards"]
                        
                        # 保存引导标志
                        if "guide" in init_data:
                            self.game_state['guide'] = init_data["guide"]
                        
                        # init成功后，发送start请求
                        threading.Timer(0.3, self._send_start).start()
                        return
                    
                    elif op_type == "start":
                        print(f"[game] ✅ start请求成功 (code={op_code})")
                        # 保存完整的start数据
                        start_data = response_data.get("data", {})
                        actions = start_data.get("actions", [])
                        
                        # 保存actions历史
                        self.game_state['actions_history'].extend(actions)
                        
                        # 处理actions
                        for action in actions:
                            action_type = action.get("type")
                            
                            if action_type == 0:  # 抽卡
                                value = action.get("value", {})
                                cards = value.get("cards", [])
                                
                                # 保存手牌
                                self.game_state['hand_cards'] = cards
                                self.game_state['deck_count'] = value.get("deckCnt", 0)
                                self.game_state['max_deck_count'] = value.get("maxDeckCnt", 0)
                                                        
                        # start成功后，开始自动游戏逻辑
                        print(f"\n[game] 🤖 开始自动游戏！")
                        self._print_game_state()
                        
                        # 调用AI决策并打牌
                        threading.Timer(1.0, self._ai_play_turn).start()
                        return
                    
                    elif op_type == "discard":
                        print(f"[game] ✅ discard请求成功 (code={op_code})")
                        # 保存完整的discard数据
                        discard_data = response_data.get("data", {})
                        actions = discard_data.get("actions", [])
                        
                        # 保存actions历史
                        self.game_state['actions_history'].extend(actions)
                        
                        # 记录换掉的卡牌索引
                        discarded_indices = set()
                        
                        # 处理actions
                        for action in actions:
                            action_type = action.get("type")
                            value = action.get("value", {})
                            
                            if action_type == 6:  # 消耗卡牌和法力
                                used_cards = value.get("useCards", [])
                                new_power = value.get("power")
                                for card in used_cards:
                                    card_name = self.game_data.get_card_name(card['id'])
                                    race_name = self.game_data.get_race_name(card['race'])
                                    print(f"       [{card['index']}] {card_name} ({race_name}/{card['point']}点)")
                                    discarded_indices.add(card['index'])
                                if new_power is not None:
                                    self.game_state['hero']['power'] = new_power
                            
                            elif action_type == 0:  # 新抽的卡牌
                                new_cards = value.get("cards", [])
                                deck_cnt = value.get("deckCnt")
                                
                                # 保留原手牌中未被换掉的牌
                                old_hand = self.game_state.get('hand_cards', [])
                                kept_cards = [c for c in old_hand if c['index'] not in discarded_indices]
                                
                                # 合并：保留的牌 + 新抽的牌
                                all_cards = kept_cards + new_cards
                                
                                # 按索引排序
                                all_cards.sort(key=lambda x: x['index'])
                                
                                # 更新手牌
                                self.game_state['hand_cards'] = all_cards
                                if deck_cnt is not None:
                                    self.game_state['deck_count'] = deck_cnt
                                
                                for card in new_cards:
                                    card_name = self.game_data.get_card_name(card['id'])
                                    race_name = self.game_data.get_race_name(card['race'])
                                    print(f"       [{card['index']}] {card_name} ({race_name}/{card['point']}点)")
                                                        
                        # 换牌成功后，继续AI决策
                        self._print_game_state()
                        threading.Timer(0.5, self._ai_play_turn).start()
                        return
                    
                    elif op_type == "playCards":
                        print(f"[game] ✅ playCards请求成功 (code={op_code})")
                        # 保存完整的playCards数据
                        play_data = response_data.get("data", {})
                        actions = play_data.get("actions", [])
                        
                        # 保存actions历史
                        self.game_state['actions_history'].extend(actions)
                        
                        # 处理actions
                        played_indices = set()
                        new_draw_count = 0
                        monster_damaged = False
                        
                        for action in actions:
                            action_type = action.get("type")
                            value = action.get("value", {})
                            
                            if action_type == 1:  # 打出牌的结果
                                use_cards = value.get("useCards", [])
                                result = value.get("result", {})
                                pattern_id = result.get("pattern", 0)
                                total_point = result.get("point", 0)
                                multiply = result.get("multiply", 1)
                                
                                pattern_name = self.game_data.get_pattern_name(pattern_id)
                                print(f"       💥 {pattern_name} | 点数:{total_point} | 倍率:×{multiply}")
                            
                            elif action_type == 2:  # 抽牌数量
                                new_draw_count = value
                                print(f"       📥 将抽 {new_draw_count} 张牌")
                            
                            elif action_type == 14:  # 移除使用的牌
                                removed_cards = value.get("cards", [])
                                for card in removed_cards:
                                    played_indices.add(card['index'])
                            
                            elif action_type == 12:  # 对怪物造成伤害
                                monster_id = value.get("id")
                                new_hp = value.get("n", [])
                                if new_hp:
                                    # 更新怪物血量
                                    if self.game_state['monster'] and self.game_state['monster'].get('id') == monster_id:
                                        self.game_state['monster']['n'] = new_hp
                                        total_hp = sum(new_hp)
                                        print(f"       🎯 怪物剩余血量: {total_hp}")
                                        monster_damaged = True
                            
                            elif action_type == 3:  # 剩余手牌数
                                remaining = value
                                print(f"       🎴 手牌剩余: {remaining} 张")
                            
                            elif action_type == 0:  # 抽到的新牌
                                new_cards = value.get("cards", [])
                                deck_cnt = value.get("deckCnt")
                                
                                if new_cards:
                                    print(f"       📥 抽到 {len(new_cards)} 张新牌:")
                                    
                                    # 移除已打出的牌
                                    old_hand = self.game_state.get('hand_cards', [])
                                    kept_cards = [c for c in old_hand if c['index'] not in played_indices]
                                    
                                    # 合并：保留的牌 + 新抽的牌
                                    all_cards = kept_cards + new_cards
                                    all_cards.sort(key=lambda x: x['index'])
                                    
                                    # 从牌库中移除已抽到的牌
                                    new_card_ids = {card['id'] for card in new_cards}
                                    old_deck = self.game_state.get('deck', [])
                                    updated_deck = []
                                    removed_count = 0
                                    
                                    for deck_card in old_deck:
                                        if deck_card['id'] in new_card_ids and removed_count < len(new_cards):
                                            removed_count += 1
                                            new_card_ids.discard(deck_card['id'])  # 移除后不再匹配该id
                                        else:
                                            updated_deck.append(deck_card)
                                    
                                    self.game_state['deck'] = updated_deck
                                    print(f"       🗑️ 从牌库移除 {removed_count} 张牌，剩余 {len(updated_deck)} 张")
                                    
                                    # 更新手牌
                                    self.game_state['hand_cards'] = all_cards
                                    if deck_cnt is not None:
                                        self.game_state['deck_count'] = deck_cnt
                                    
                                    for card in new_cards:
                                        card_name = self.game_data.get_card_name(card['id'])
                                        race_name = self.game_data.get_race_name(card['race'])
                                        print(f"         [{card['index']}] {card_name} ({race_name}/{card['point']}点)")
                        
                        # 打牌成功后，显示游戏状态并继续AI决策
                        self._print_game_state()
                        
                        # 检查怪物是否还活着
                        if self.game_state.get('monster'):
                            monster_hp = sum(self.game_state['monster'].get('n', []))
                            if monster_hp > 0:
                                # 怪物还活着，继续战斗
                                print(f"\n[game] 🤖 怪物还活着，继续AI决策...")
                                threading.Timer(0.8, self._ai_play_turn).start()
                            else:
                                print(f"\n[game] 🎉 怪物已击败！")
                        else:
                            # 继续AI决策
                            threading.Timer(0.8, self._ai_play_turn).start()
                        return
        
        # 保存roomId
        if "roomId" in data:
            self.room_id = data.get("roomId")
            print(f"[game] 🎯 获得房间ID: {self.room_id}")
            # 收到roomId后，发送joinRoom请求
            threading.Timer(0.3, self._send_join_room).start()
            return
    
    def _handle_status_change(self, origin_status, current_status):
        """处理状态变化"""
        # 2 -> 3: 房间创建，需要发送loadingOk
        if origin_status == 2 and current_status == 3:
            # print(f"[game] 📤 房间已创建，发送loadingOk...")
            threading.Timer(0.3, self._send_loading_ok).start()
        
        # 3 -> 4: 加载完成，再次发送loadingOk
        elif origin_status == 3 and current_status == 4:
            # print(f"[game] 📤 加载阶段1完成，再次发送loadingOk...")
            threading.Timer(0.3, self._send_loading_ok).start()
        
        # 4 -> 5: 游戏开始，发送init请求
        elif origin_status == 4 and current_status == 5:
            # print(f"[game] 🎮 游戏开始，发送init请求...")
            threading.Timer(0.3, self._send_init).start()
        
        # 5 -> 6: 游戏结束，发送结算请求
        elif origin_status == 5 and current_status == 6:
            print(f"\n[game] 🏁 游戏结束！")
            print(f"[game] ⏱️  等待0.5秒后发送结算请求...")
            threading.Timer(0.5, self._send_settle_request).start()
    
    def _start_heartbeat(self, interval_seconds):
        """启动心跳定时器"""
        if self.heartbeat_timer:
            self.heartbeat_timer.cancel()
        
        self.heartbeat_interval = interval_seconds
        
        if self.heartbeat_interval > 0:
            # print(f"[heartbeat] 🔄 启动心跳定时器，间隔 {self.heartbeat_interval}秒")
            self._schedule_heartbeat()
    
    def _schedule_heartbeat(self):
        """调度下一次心跳"""
        if self.stop_flag:
            return
        
        self.heartbeat_timer = threading.Timer(self.heartbeat_interval, self._do_heartbeat)
        self.heartbeat_timer.daemon = True
        self.heartbeat_timer.start()
    
    def _do_heartbeat(self):
        """发送心跳包（使用03 HANDSHAKE_ACK）"""
        try:
            pkg = make_pkg(PKG_HANDSHAKE_ACK, b"")
            # print(f"[send] 💓 定期心跳包 [hex: {pkg[:8].hex()}] (type={PKG_HANDSHAKE_ACK})")
            self.ws.send(pkg, opcode=websocket.ABNF.OPCODE_BINARY)
        except Exception as e:
            print(f"[heartbeat] ❌ 心跳发送失败: {e}")
        finally:
            self._schedule_heartbeat()
    
    def _start_game_sequence(self):
        """开始游戏序列：显示游戏信息并发送第一个请求"""
        # print("="*60)
        # print("🎮 游戏信息")
        # print("="*60)
        
        # 显示基本信息
        # game_id = self.battle_info.get("game_id", "未知")
        # current_level = self.battle_info.get("current_level", 0)
        # levels = self.battle_info.get("levels", [])
        
        # print(f"\n游戏ID: {game_id}")
        # print(f"当前关卡: {current_level}/{len(levels)}")
        
        # 显示英雄信息
        # hero_id = self.battle_info.get("hero_id", 0)
        # hp = self.battle_info.get("hp", 0)
        # power = self.battle_info.get("power", 0)
        
        # print(f"\n英雄ID: {hero_id}")
        # print(f"生命值: {hp}")
        # print(f"能量: {power}")
        
        # 显示关卡列表
        # print(f"\n关卡列表:")
        # for idx, level in enumerate(levels, 1):
        #     level_id = level.get("level_id", "?")
        #     status = level.get("status", 0)
        #     boss_id = level.get("boss_id", "?")
        #     status_text = "✅ 当前" if status == 2 else "🔒 未解锁" if status == 1 else "❓"
        #     print(f"  {idx}. Boss:{boss_id} ({status_text})")
        
        # print("\n" + "="*60)
        print("\n[game] 🚀 开始游戏流程...\n")
        
        # 发送第一个请求: connector.entryHandler.entry
        self._send_entry()
    
    def _send_entry(self):
        """发送entry请求"""
        payload = {
            "roleId": self.role_id,
            "token": self.token
        }
        # print(f"[send] 📤 发送 entry 请求...")
        self._send_data_packet(payload, route_name="connector.entryHandler.entry")
    
    def _send_heartbeat_before_match(self):
        """在startMatch之前发送心跳包"""
        try:
            pkg = make_pkg(PKG_HEARTBEAT, b"")
            print(f"[send] 💓 心跳包 [hex: {pkg[:8].hex()}] (在startMatch之前)")
            self.ws.send(pkg, opcode=websocket.ABNF.OPCODE_BINARY)
            # 发送心跳后，延迟发送startMatch
            threading.Timer(0.3, self._send_start_match).start()
        except Exception as e:
            print(f"[send] ❌ 发送心跳失败: {e}")
    
    def _send_start_match(self):
        """发送startMatch请求"""
        payload = {
            "roleId": self.role_id,
            "mode": ""
        }
        # print(f"[send] 📤 发送 startMatch 请求...")
        self._send_data_packet(payload, route_name="match.matchHandler.startMatch")
    
    def _send_join_room(self):
        """发送joinRoom请求"""
        if not self.room_id:
            print(f"[send] ⚠️ 没有room_id，无法发送joinRoom")
            return
        
        payload = {
            "roleId": self.role_id,
            "roomId": self.room_id
        }
        # print(f"[send] 📤 发送 joinRoom 请求...")
        self._send_data_packet(payload, route_name="connector.entryHandler.joinRoom")
    
    def _send_loading_ok(self):
        """发送loadingOk请求"""
        if not self.room_id:
            print(f"[send] ⚠️ 没有room_id，无法发送loadingOk")
            return
        
        payload = {
            "roleId": self.role_id,
            "roomId": self.room_id
        }
        # print(f"[send] 📤 发送 loadingOk 请求...")
        self._send_data_packet(payload, route_name="battle.battleHandler.loadingOk")
    
    def _send_init(self):
        """发送init请求"""
        if not self.room_id:
            print(f"[send] ⚠️ 没有room_id，无法发送init")
            return
        
        payload = {
            "type": "init",
            "data": {},
            "roleId": self.role_id,
            "roomId": self.room_id
        }
        # print(f"[send] 📤 发送 init 请求...")
        self._send_data_packet(payload, route_name="battle.battleHandler.operate")
    
    def _send_start(self):
        """发送start请求"""
        if not self.room_id:
            print(f"[send] ⚠️ 没有room_id，无法发送start")
            return
        
        payload = {
            "type": "start",
            "data": {},
            "roleId": self.role_id,
            "roomId": self.room_id
        }
        # print(f"[send] 📤 发送 start 请求...")
        self._send_data_packet(payload, route_name="battle.battleHandler.operate")
    
    def _ai_play_turn(self):
        """AI执行一回合"""
        if self.stop_flag:
            return
        
        # 传递完整的牌库分析数据给AI决策
        deck_analysis = self.game_state.get('deck_analysis')
        action = self.game_ai.decide_next_action(
            self.game_state,
            deck_analysis=deck_analysis
        )
        
        if not action:
            print("[game] ⚠️ AI没有返回有效操作")
            return
        
        action_type = action.get("type")
        if action_type == "playCards":
            cards = action.get("data", {}).get("cards", [])
            if cards:
                self._send_play_cards(cards)
        elif action_type == "discard":
            cards = action.get("data", {}).get("cards", [])
            if cards:
                self._send_discard_cards(cards)
        else:
            print(f"[game] ⚠️ AI返回了未知操作类型: {action_type}")
    
    def _send_play_cards(self, card_indices):
        """发送打牌请求
        
        Args:
            card_indices: 卡牌索引列表，如 [4, 3, 2, 1, 0]
        """
        if not self.room_id:
            print(f"[send] ⚠️ 没有room_id，无法发送playCards")
            return
        
        payload = {
            "type": "playCards",
            "data": {
                "cards": card_indices
            },
            "roleId": self.role_id,
            "roomId": self.room_id
        }
        
        # 显示打出的牌
        print(f"\n[game] 🎴 打出 {len(card_indices)} 张牌: {card_indices}")
        for idx in card_indices:
            card = next((c for c in self.game_state['hand_cards'] if c['index'] == idx), None)
            if card:
                card_name = self.game_data.get_card_name(card['id'])
                race_name = self.game_data.get_race_name(card['race'])
                print(f"       [{idx}] {card_name} ({race_name}/{card['point']}点)")
        
        self._send_data_packet(payload, route_name="battle.battleHandler.operate")
        # 
        # self._send_data_packet(payload, route_name="battle.battleHandler.operate")
    
    def _send_discard_cards(self, card_indices):
        """发送换牌请求
        
        Args:
            card_indices: 要换掉的卡牌索引列表，如 [3, 4, 5]
        """
        if not self.room_id:
            print(f"[send] ⚠️ 没有room_id，无法发送discard")
            return
        
        payload = {
            "type": "discard",
            "data": {
                "cards": card_indices
            },
            "roleId": self.role_id,
            "roomId": self.room_id
        }
        
        self._send_data_packet(payload, route_name="battle.battleHandler.operate")
    
    def _send_settle_request(self):
        """游戏结束，保存结算信息并断开连接"""
        
        # 保存结算需要的信息到battle_info（供外部使用）
        self.battle_info['settle_room_id'] = self.room_id
                
        # 直接断开WebSocket，外部会调用settle接口
        threading.Timer(1.0, self.disconnect).start()
    
    def _display_settle_result(self, data):
        """显示结算结果
        
        Args:
            data: 结算数据
        """
        print("\n" + "="*60)
        print("🎊 战斗结算")
        print("="*60)
        
        # 伤害统计
        total_damage = data.get("total_damage", 0)
        print(f"💥 总伤害: {total_damage}")
        
        # 奖励统计
        coin_change = data.get("coin_change", 0)
        coins = data.get("coins", 0)
        if coin_change > 0:
            print(f"💰 获得金币: +{coin_change} (总计: {coins})")
        else:
            print(f"💰 当前金币: {coins}")
        
        # 英雄状态
        hero_id = data.get("hero_id", 0)
        hp = data.get("hp", 0)
        power = data.get("power", 0)
        hero_name = self.game_data.get_hero_name(hero_id)
        print(f"🦸 {hero_name}: HP={hp} 能量={power}")
        
        # 关卡进度
        current_level = data.get("current_level", 0)
        stage = data.get("stage", 0)
        levels = data.get("levels", [])
        
        stage_names = {
            0: "未知",
            1: "战斗阶段",
            2: "商店阶段",
            3: "其他阶段"
        }
        stage_name = stage_names.get(stage, f"阶段{stage}")
        
        print(f"\n📍 关卡进度: {current_level}/{len(levels)} ({stage_name})")
        
        # 显示关卡列表
        if levels:
            print(f"\n关卡状态:")
            for level in levels:
                level_id = level.get("level_id")
                status = level.get("status")
                boss_id = level.get("boss_id")
                boss_name = self.game_data.get_monster_name(boss_id)
                
                if status == 1:
                    status_text = "🔓 已解锁"
                elif status == 2:
                    status_text = "✅ 当前"
                else:
                    status_text = "🔒 未解锁"
                
                print(f"  {status_text} 关卡{level_id}: {boss_name}")
        
        # 牌组信息
        deck = data.get("deck", [])
        new_cards = [c for c in deck if c.get("is_new", False)]
        if new_cards:
            print(f"\n🆕 新获得卡牌:")
            for card in new_cards:
                card_id = card.get("id")
                card_name = self.game_data.get_card_name(card_id)
                print(f"  • {card_name}")
        print(f"\n📚 牌组总数: {len(deck)} 张")
        
        # 装备信息
        equipages = data.get("equipages", [])
        max_equipage_cnt = data.get("max_equipage_cnt", 0)
        print(f"🎒 装备槽位: {len(equipages)}/{max_equipage_cnt}")
        if equipages:
            for equip_id in equipages:
                equip_name = self.game_data.get_equipage_name(equip_id)
                print(f"  • {equip_name}")
        
        # 商店信息
        shop_equipages = data.get("shop_equipages", [])
        if shop_equipages:
            refresh_price = data.get("refresh_price", 1)
            print(f"\n🏪 商店装备 (刷新消耗: {refresh_price}金币):")
            for item in shop_equipages:
                equip_id = item.get("id")
                price = item.get("price")
                status = item.get("status")
                equip_name = self.game_data.get_equipage_name(equip_id)
                status_text = "已售" if status == 1 else "可购买"
                print(f"  • {equip_name} - {price}金币 ({status_text})")
        
        print("="*60)
    
    def _handle_shop_phase(self, settle_data):
        """处理商店阶段
        
        Args:
            settle_data: 结算数据，包含商店信息
        """
        coins = settle_data.get("coins", 0)
        shop_equipages = settle_data.get("shop_equipages", [])
        equipages = settle_data.get("equipages", [])
        max_equipage_cnt = settle_data.get("max_equipage_cnt", 6)
        
        print(f"\n[shop] 💰 当前金币: {coins}")
        print(f"[shop] 🎲 装备槽位: {len(equipages)}/{max_equipage_cnt}")
        print(f"[shop] 🏪 商店装备数: {len(shop_equipages)}")
        
        # 使用牌库分析评估装备价值
        deck_race_stats = self.game_state.get('deck_race_stats')
        preferred_race = self.game_state.get('preferred_race')
        
        if deck_race_stats and preferred_race and shop_equipages:
            from mini_game_logic import rank_equipages_by_value
            
            ranked_equipages = rank_equipages_by_value(shop_equipages, deck_race_stats, preferred_race, equipages)
            
            print(f"\n[shop] 📊 装备价值评估（按性价比排序）:")
            for idx, item in enumerate(ranked_equipages[:5], 1):  # 只显示前5个
                print(f"  {idx}. {item['equip_name']} - {item['price']}金币 | 价值:{item['value']:.1f} 性价比:{item['value_per_coin']:.2f}")
            
            if len(ranked_equipages) > 5:
                print(f"  ... 还有 {len(ranked_equipages) - 5} 个装备")
        
        # 保存商店购买推荐（供外部使用）
        self.battle_info['shop_recommendations'] = {
            'deck_race_stats': deck_race_stats,
            'preferred_race': preferred_race
        }
        
        # 简单策略：跳过商店
        print(f"[shop] ⏭️ 跳过商店，准备继续下一关...")
        
        # 断开WebSocket连接
        self.disconnect()
        
        # 等待断开完成后调用continue
        # 这里需要外部调用，因为WebSocket没有cookie
        print(f"\n[shop] ⚠️ 需要外部调用 continue_game 继续游戏")
    
    def _print_game_state(self):
        """打印当前游戏状态"""
        print(f"\n" + "="*60)
        print(f"📊 当前游戏状态")
        print("="*60)
        
        # 怪物信息
        if self.game_state['monster']:
            monster_id = self.game_state['monster'].get('id')
            monster_hp = self.game_state['monster'].get('hp')
            monster_max_hp = self.game_state['monster'].get('maxHp')
            monster_name = self.game_data.get_monster_name(monster_id)
            print(f"👾 怪物: {monster_name} HP:{monster_hp}/{monster_max_hp}")
            
            # 显示能力
            abilities = self.game_state['monster'].get('abilities', [])
            if abilities:
                print(f"   能力:")
                for ability in abilities:
                    # 能力可能是ID（整数）或字典对象
                    if isinstance(ability, dict):
                        ability_id = ability.get('id')
                    else:
                        ability_id = ability
                    
                    ability_name = self.game_data.get_ability_name(ability_id)
                    ability_desc = self.game_data.get_ability_desc(ability_id)
                    print(f"     • {ability_name}: {ability_desc}")
        
        # 英雄信息
        if self.game_state['hero']:
            hero_id = self.game_state['hero'].get('id')
            hero_hp = self.game_state['hero'].get('hp')
            hero_max_hp = self.game_state['hero'].get('maxHp')
            hero_power = self.game_state['hero'].get('power')
            hero_max_power = self.game_state['hero'].get('maxPower')
            hero_name = self.game_data.get_hero_name(hero_id)
            print(f"🦸 英雄: {hero_name} HP:{hero_hp}/{hero_max_hp} 能量:{hero_power}/{hero_max_power}")
        
        # 手牌信息
        hand_cards = self.game_state['hand_cards']
        print(f"🎴 手牌: {len(hand_cards)} 张")
        for card in hand_cards:
            card_name = self.game_data.get_card_name(card['id'])
            race_name = self.game_data.get_race_name(card['race'])
            print(f"   [{card['index']}] {card_name} ({race_name}/{card['point']}点)")
        
        # 牌堆信息
        print(f"📚 牌堆: {self.game_state['deck_count']}/{self.game_state['max_deck_count']}")
        print("="*60)
    
    def _send_data_packet(self, payload, route_name=None):
        """发送DATA数据包
        
        Args:
            payload: JSON数据
            route_name: 路由名称，如 "connector.entryHandler.entry"
        """
        try:
            # 构造JSON body
            json_str = json.dumps(payload, separators=(',', ':'), ensure_ascii=False)
            json_body = json_str.encode('utf-8')
            
            # 构造Pomelo消息格式
            message = bytearray()
            
            # 请求ID递增
            self.request_id += 1
            
            # 如果指定了路由名称，使用路由字典
            if route_name and route_name in self.route_dict:
                route_id = self.route_dict[route_name]
                
                # flags: type << 1 | (compressRoute ? 1 : 0)
                # type=0 (REQUEST), compressRoute=1 (使用路由ID)
                msg_type = 0
                flags = (msg_type << 1) | 1
                message.append(flags)
                
                # 请求ID (varint编码)
                req_id_bytes = encode_varint(self.request_id)
                message.extend(req_id_bytes)
                
                # 路由ID (2字节大端)
                message.append((route_id >> 8) & 0xFF)
                message.append(route_id & 0xFF)
                
            else:
                # flags: type << 1 | 0 (不压缩路由)
                msg_type = 0
                flags = (msg_type << 1) | 0
                message.append(flags)
                
                # 请求ID (varint编码)
                req_id_bytes = encode_varint(self.request_id)
                message.extend(req_id_bytes)
                
                # 路由字符串 (1字节长度 + 字符串)
                if route_name:
                    route_bytes = route_name.encode('utf-8')
                    message.append(len(route_bytes))
                    message.extend(route_bytes)
            
            # 添加JSON body
            message.extend(json_body)
            
            # 构造完整数据包：PKG_DATA + 长度 + body
            pkg = make_pkg(PKG_DATA, bytes(message))
            
            # 打印完整包的前8字节（包括04包类型）
            # if route_name:
            #     print(f"[send] 📤 DATA包 [hex: {format_pkg_hex(pkg)}] req_id={self.request_id} route={route_name}(id={self.route_dict.get(route_name, '?')}): {json_str}")
            # else:
            #     print(f"[send] 📤 DATA包 [hex: {format_pkg_hex(pkg)}] req_id={self.request_id} (no route): {json_str}")
            
            self.ws.send(pkg, opcode=websocket.ABNF.OPCODE_BINARY)
        except Exception as e:
            print(f"[send] ❌ 发送失败: {e}")
            import traceback
            traceback.print_exc()
    
    def disconnect(self):
        """断开WebSocket连接"""
        if self.stop_flag:
            return  # 已经在断开中
            
        print("\n[ws] 正在断开连接...")
        self.stop_flag = True
        
        # 取消心跳定时器
        if self.heartbeat_timer:
            self.heartbeat_timer.cancel()
            self.heartbeat_timer = None
        
        # 关闭WebSocket连接
        if self.ws:
            try:
                self.ws.close()
            except:
                pass
        
        # 等待线程结束（最多2秒）
        if self.thread and self.thread.is_alive():
            self.thread.join(timeout=2)
            if self.thread.is_alive():
                print("[ws] ⚠️ WebSocket线程未能及时结束")
        
        print("[ws] ✅ 连接已断开")
    
    def wait(self):
        """等待WebSocket线程结束"""
        if not self.thread:
            return
        
        try:
            # 使用循环检查而不是无限阻塞，让Ctrl+C可以响应
            while self.thread.is_alive() and not self.stop_flag:
                self.thread.join(timeout=1.0)  # 每秒检查一次
        except KeyboardInterrupt:
            print("\n[ws] 收到中断信号，正在关闭...")
            self.disconnect()
            raise  # 重新抛出KeyboardInterrupt让主程序处理

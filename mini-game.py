#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
mini-game 主程序
芬利的探险之旅小游戏自动化工具
"""
import sys
import json
import os
from mini_config import GAME_TYPE_SELECT_URL, TRIPS_LIST_URL, GAME_START_URL, GAME_CONTINUE_URL, BATTLE_START_URL, SETTLE_URL, SHOP_BUY_URL, LEVEL_COMPLETE_URL, CARDS_SELECT_URL, CARDS_FOLD_URL
from mini_utils import (
    validate_and_get_cookie,
    make_request,
    print_json
)
from mini_websocket import MiniGameWebSocket
from mini_game_data import analyze_deck_composition


def load_game_data(filename='mini-game-data.json'):
    """加载游戏数据文件
    
    Args:
        filename: 数据文件名
        
    Returns:
        dict: 游戏数据，如果加载失败返回None
    """
    if not os.path.exists(filename):
        print(f"[数据] ⚠️ 数据文件 {filename} 不存在")
        return None
    
    try:
        with open(filename, 'r', encoding='utf-8') as f:
            data = json.load(f)
        print(f"[数据] ✅ 成功加载数据文件 {filename}")
        return data
    except Exception as e:
        print(f"[数据] ❌ 加载数据文件失败: {e}")
        return None


def get_game_types(cookie):
    """获取游戏类型列表
    
    Args:
        cookie: 用户cookie
        
    Returns:
        dict: 游戏类型数据，格式为:
        {
            "types": [
                {
                    "type": 1,
                    "status": 2,
                    "progress": 0,
                    "game_id": "",
                    "challenge_chance": -1
                },
                ...
            ]
        }
    """
    print("\n[游戏] 正在获取游戏类型...")
    
    response = make_request(GAME_TYPE_SELECT_URL, cookie, method="GET")
    
    if not response:
        print("[游戏] ❌ 获取游戏类型失败")
        return None
    
    # 检查响应格式
    if response.get("code") != 0:
        print(f"[游戏] ❌ 服务器返回错误: {response.get('message', '未知错误')}")
        print_json(response, "完整响应")
        return None
    
    data = response.get("data")
    if not data or "types" not in data:
        print("[游戏] ❌ 响应数据格式错误")
        print_json(response, "完整响应")
        return None
    
    # 修正状态：status=3且game_id为空表示已通关
    for game_type in data.get("types", []):
        if game_type.get("status") == 3 and not game_type.get("game_id", ""):
            game_type["status"] = 4  # 标记为已通关
    
    print(f"[游戏] ✅ 成功获取游戏类型，共 {len(data['types'])} 个类型")
    return data


def display_game_types(game_data, game_metadata):
    """显示游戏类型信息
    
    Args:
        game_data: 游戏类型数据（从API获取）
        game_metadata: 游戏元数据（从mini-game-data.json加载）
    """
    types = game_data.get("types", [])
    trip_data = game_metadata.get("trip", {}) if game_metadata else {}
    
    print("\n" + "="*60)
    print("🎮 游戏类型列表")
    print("="*60)
    
    # 状态映射
    status_map = {
        1: "🔒 未解锁",
        2: "✅ 可开始",
        3: "🎯 进行中",
        4: "🎊 已通关"
    }
    
    for game_type in types:
        type_id = game_type.get("type", 0)
        status = game_type.get("status", 0)
        progress = game_type.get("progress", 0)
        game_id = game_type.get("game_id", "")
        challenge_chance = game_type.get("challenge_chance", -1)
        
        # 如果status=3但game_id为空，说明已通关
        if status == 3 and not game_id:
            status = 4  # 标记为已通关
        
        status_text = status_map.get(status, f"❓ 未知({status})")
        
        # 从trip_data中查找对应type的关卡
        type_trips = []
        for trip_id, trip_info in trip_data.items():
            if trip_info.get("type") == type_id:
                type_trips.append(trip_info)
        
        # 显示类型信息
        print(f"\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
        if type_trips:
            # 使用第一个匹配的关卡名称作为类型描述
            first_trip = type_trips[0]
            type_name = first_trip.get("name", f"类型{type_id}")
            type_desc = first_trip.get("desc", "")
            
            print(f"📌 {type_name}")
            if type_desc:
                print(f"   {type_desc}")
        else:
            print(f"📌 类型 {type_id}")
        
        print(f"\n   状态: {status_text}")
        print(f"   进度: {progress}")
        
        if game_id:
            print(f"   游戏ID: {game_id}")
        
        if challenge_chance >= 0:
            print(f"   挑战机会: {challenge_chance}")
        else:
            print(f"   挑战机会: 无限制")
        
        # 显示该类型下的所有关卡
        if type_trips and len(type_trips) > 1:
            print(f"\n   包含关卡 ({len(type_trips)}个):")
            for idx, trip in enumerate(type_trips, 1):
                trip_name = trip.get("name", "未知")
                trip_id = trip.get("id", "")
                print(f"     {idx}. {trip_name} (ID: {trip_id})")
    
    print("\n" + "="*60)


def select_game_mode(game_data, game_metadata):
    """让用户选择游戏模式
    
    Args:
        game_data: 游戏类型数据
        game_metadata: 游戏元数据（从mini-game-data.json加载）
        
    Returns:
        dict: 选择的游戏类型信息，如果取消返回None
    """
    types = game_data.get("types", [])
    trip_data = game_metadata.get("trip", {}) if game_metadata else {}
    
    # 过滤出可开始的游戏类型（排除状态1=未解锁，其他都可以玩）
    available_types = [t for t in types if t.get("status") != 1]
    
    if not available_types:
        print("\n[提示] ⚠️ 当前没有可开始的游戏类型")
        return None
    
    print("\n" + "="*60)
    print("请选择游戏模式:")
    print("="*60)
    
    for idx, game_type in enumerate(available_types, 1):
        type_id = game_type.get("type", 0)
        status = game_type.get("status", 0)
        
        # 从trip_data中查找对应type的名称
        type_name = f"类型 {type_id}"  # 默认名称
        for trip_id, trip_info in trip_data.items():
            if trip_info.get("type") == type_id:
                type_name = trip_info.get("name", f"类型 {type_id}")
                break
        
        # 显示状态标识
        status_label = ""
        if status == 2:
            status_label = ""  # 未开始，不显示
        elif status == 3:
            status_label = " [进行中]"
        elif status == 4:
            status_label = " [已通关]"
        
        print(f"{idx}. {type_name}{status_label}")
    
    print("0. 退出")
    print("="*60)
    
    while True:
        try:
            choice = input("\n请输入选项 (0-{}): ".format(len(available_types))).strip()
            choice_num = int(choice)
            
            if choice_num == 0:
                return None
            
            if 1 <= choice_num <= len(available_types):
                selected = available_types[choice_num - 1]
                print(f"\n[选择] ✅ 已选择类型 {selected.get('type')}")
                return selected
            else:
                print(f"[错误] ❌ 请输入 0-{len(available_types)} 之间的数字")
        except ValueError:
            print("[错误] ❌ 请输入有效的数字")
        except KeyboardInterrupt:
            print("\n")
            return None


def start_game(cookie, trip_id, hero_id=20001):
    """开始游戏
    
    Args:
        cookie: 用户cookie
        trip_id: 旅程ID
        hero_id: 英雄ID，默认20001
        
    Returns:
        dict: 游戏数据，失败返回None
    """
    print(f"\n[游戏] 正在开始游戏 (trip_id={trip_id}, hero={hero_id})...")
    
    payload = {
        "trip_id": trip_id,
        "hero": hero_id
    }
    
    response = make_request(GAME_START_URL, cookie, method="POST", json_data=payload)
    
    if not response:
        print("[游戏] ❌ 开始游戏失败")
        return None
    
    # 检查响应格式
    if response.get("code") != 0:
        print(f"[游戏] ❌ 服务器返回错误: {response.get('message', '未知错误')}")
        print_json(response, "完整响应")
        return None
    
    data = response.get("data")
    if not data:
        print("[游戏] ❌ 响应数据格式错误")
        print_json(response, "完整响应")
        return None
    
    print(f"[游戏] ✅ 游戏开始成功！")
    print(f"[游戏] 游戏ID: {data.get('game_id')}")
    print(f"[游戏] 当前关卡: {data.get('current_level')}/{len(data.get('levels', []))}")
    print(f"[游戏] 英雄HP: {data.get('hp')}")
    print(f"[游戏] 卡组数量: {len(data.get('deck', []))}")
    
    # 分析牌库组成
    deck = data.get('deck', [])
    if deck:
        deck_analysis = analyze_deck_composition(deck)
        data['deck_analysis'] = deck_analysis
        # 保留旧字段以兼容现有代码
        data['deck_race_stats'] = deck_analysis.get('race_stats')
        data['preferred_race'] = deck_analysis.get('preferred_race')
    
    return data


def get_trips_list(cookie, type_id):
    """获取指定类型的关卡列表
    
    Args:
        cookie: 用户cookie
        type_id: 类型ID
        
    Returns:
        list: 关卡列表，失败返回None
    """
    print(f"\n[游戏] 正在获取类型{type_id}的关卡列表...")
    
    url = f"{TRIPS_LIST_URL}?type={type_id}"
    response = make_request(url, cookie, method="GET")
    
    if not response:
        print("[游戏] ❌ 获取关卡列表失败")
        return None
    
    # 检查响应格式
    if response.get("code") != 0:
        print(f"[游戏] ❌ 服务器返回错误: {response.get('message', '未知错误')}")
        print_json(response, "完整响应")
        return None
    
    data = response.get("data")
    if not data or "trips" not in data:
        print("[游戏] ❌ 响应数据格式错误")
        print_json(response, "完整响应")
        return None
    
    trips = data.get("trips", [])
    print(f"[游戏] ✅ 成功获取关卡列表，共 {len(trips)} 个关卡")
    return trips


def select_trip(trips, game_metadata):
    """让用户选择具体的关卡
    
    Args:
        trips: 关卡列表
        game_metadata: 游戏元数据
        
    Returns:
        dict: 选择的关卡信息，如果取消返回None
    """
    trip_data = game_metadata.get("trip", {}) if game_metadata else {}
    boss_data = game_metadata.get("boss", {}) if game_metadata else {}
    
    # 状态映射
    status_map = {
        1: "🔒 未解锁",
        2: "✅ 可开始",
        3: "🎯 进行中",
        4: "🎊 已通关"
    }
    
    print("\n" + "="*60)
    print("📋 关卡列表")
    print("="*60)
    
    available_trips = []
    for trip in trips:
        trip_id = trip.get("trip_id", 0)
        status = trip.get("status", 0)
        boss_id = trip.get("boss_id", 0)
        progress = trip.get("progress", 0)
        game_id = trip.get("game_id", "")
        left_time = trip.get("left_unlocked_time", -1)
        
        # 只显示可用的关卡（status=2或3）
        if status not in [2, 3]:
            continue
        
        available_trips.append(trip)
        
        # 从元数据中获取关卡名称
        trip_info = trip_data.get(str(trip_id), {})
        trip_name = trip_info.get("name", f"关卡{trip_id}")
        trip_desc = trip_info.get("desc", "")
        
        # 获取Boss名称
        boss_info = boss_data.get(str(boss_id), {})
        boss_name = boss_info.get("name", f"Boss {boss_id}")
        
        # 如果status=3但game_id为空，说明已通关
        if status == 3 and not game_id:
            status = 4
        
        idx = len(available_trips)
        status_text = status_map.get(status, f"❓ 未知({status})")
        
        print(f"\n{idx}. {trip_name}")
        if trip_desc:
            print(f"   描述: {trip_desc}")
        print(f"   Boss: {boss_name}")
        print(f"   状态: {status_text}")
        if progress > 0:
            print(f"   进度: {progress}")
        if game_id:
            print(f"   游戏ID: {game_id}")
    
    print("\n" + "="*60)
    
    if not available_trips:
        print("\n[提示] ⚠️ 当前没有可用的关卡")
        return None
    
    # 用户选择
    while True:
        try:
            choice = input(f"\n请选择关卡 (1-{len(available_trips)}, 0=取消): ").strip()
            
            if choice == "0":
                return None
            
            choice_num = int(choice)
            if 1 <= choice_num <= len(available_trips):
                selected = available_trips[choice_num - 1]
                trip_id = selected.get("trip_id")
                trip_info = trip_data.get(str(trip_id), {})
                trip_name = trip_info.get("name", f"关卡{trip_id}")
                print(f"\n[选择] ✅ 已选择: {trip_name}")
                return selected
            else:
                print(f"[错误] ❌ 请输入 1-{len(available_trips)} 之间的数字")
        
        except ValueError:
            print("[错误] ❌ 请输入有效的数字")
        except KeyboardInterrupt:
            print("\n")
            return None


def select_hero(game_metadata):
    """让用户选择英雄
    
    Args:
        game_metadata: 游戏元数据
        
    Returns:
        int: 选择的英雄ID，如果取消返回None
    """
    hero_data = game_metadata.get("hero", {}) if game_metadata else {}
    
    if not hero_data:
        print("\n[提示] ⚠️ 未找到英雄数据，使用默认英雄")
        return 20001
    
    print("\n" + "="*60)
    print("🦸 选择英雄")
    print("="*60)
    
    # 按ID排序英雄列表
    heroes = sorted(hero_data.items(), key=lambda x: int(x[0]))
    
    for idx, (hero_id, hero_info) in enumerate(heroes, 1):
        name = hero_info.get("name", f"英雄{hero_id}")
        hp = hero_info.get("hp", 0)
        power = hero_info.get("power", 0)
        coin = hero_info.get("coin", 0)
        equip_cnt = hero_info.get("equip_cnt", 6)
        desc = hero_info.get("desc", "")
        
        print(f"\n{idx}. {name}")
        print(f"   生命值: {hp} | 法力: {power} | 初始金币: {coin} | 装备槽: {equip_cnt}")
        if desc:
            print(f"   特性: {desc}")
    
    print("\n" + "="*60)
    
    # 用户选择
    while True:
        try:
            choice = input(f"\n请选择英雄 (1-{len(heroes)}, 0=取消): ").strip()
            
            if choice == "0":
                return None
            
            choice_num = int(choice)
            if 1 <= choice_num <= len(heroes):
                hero_id = int(heroes[choice_num - 1][0])
                hero_name = heroes[choice_num - 1][1].get("name", f"英雄{hero_id}")
                print(f"\n[选择] ✅ 已选择英雄: {hero_name}")
                return hero_id
            else:
                print(f"[错误] ❌ 请输入 1-{len(heroes)} 之间的数字")
        
        except ValueError:
            print("[错误] ❌ 请输入有效的数字")
        except KeyboardInterrupt:
            print("\n")
            return None


def settle_game(cookie, game_id, current_level, room_id):
    """发送游戏结算请求
    
    Args:
        cookie: 用户cookie
        game_id: 游戏ID
        current_level: 当前关卡
        room_id: 房间ID
        
    Returns:
        dict: 结算数据，失败返回None
    """
    print(f"\n[游戏] 📊 发送结算请求...")
    
    payload = {
        "room_id": room_id,
        "game_id": game_id,
        "current_level": current_level
    }
    
    response = make_request(SETTLE_URL, cookie, method="POST", json_data=payload)
    
    if not response:
        print("[游戏] ❌ 结算请求失败")
        return None
    
    data = response.get("data", {})
    
    # 显示结算结果
    total_damage = data.get("total_damage", 0)
    print(f"\n💥 总伤害: {total_damage}")
    
    coin_change = data.get("coin_change", 0)
    coins = data.get("coins", 0)
    if coin_change > 0:
        print(f"💰 获得金币: +{coin_change} (总计: {coins})")
    
    return data


def continue_game(cookie, game_id, hero_id=20001):
    """继续游戏
    
    Args:
        cookie: 用户cookie
        game_id: 游戏ID
        hero_id: 英雄ID，默认20001
        
    Returns:
        dict: 游戏数据，失败返回None
    """
    print(f"\n[游戏] 正在继续游戏 (game_id={game_id}, hero={hero_id})...")
    
    payload = {
        "game_id": game_id,
        "hero": hero_id
    }
    
    response = make_request(GAME_CONTINUE_URL, cookie, method="POST", json_data=payload)
    
    if not response:
        print("[游戏] ❌ 继续游戏失败")
        return None
    
    # 检查响应格式
    if response.get("code") != 0:
        print(f"[游戏] ❌ 服务器返回错误: {response.get('message', '未知错误')}")
        print_json(response, "完整响应")
        return None
    
    data = response.get("data")
    if not data:
        print("[游戏] ❌ 响应数据格式错误")
        print_json(response, "完整响应")
        return None
    
    print(f"[游戏] ✅ 游戏继续成功！")
    print(f"[游戏] 游戏ID: {data.get('game_id')}")
    print(f"[游戏] 当前关卡: {data.get('current_level')}/{len(data.get('levels', []))}")
    print(f"[游戏] 英雄HP: {data.get('hp')}")
    print(f"[游戏] 卡组数量: {len(data.get('deck', []))}")
    
    # 分析牌库组成
    deck = data.get('deck', [])
    if deck:
        deck_analysis = analyze_deck_composition(deck)
        data['deck_analysis'] = deck_analysis
        # 保留旧字段以兼容现有代码
        data['deck_race_stats'] = deck_analysis.get('race_stats')
        data['preferred_race'] = deck_analysis.get('preferred_race')
    
    return data


def get_battle_info(cookie, game_id):
    """获取对战信息
    
    Args:
        cookie: 用户cookie
        game_id: 游戏ID
        
    Returns:
        dict: 对战信息，失败返回None
    """
    print(f"\n[对战] 正在获取对战信息 (game_id={game_id})...")
    
    payload = {
        "game_id": game_id
    }
    
    response = make_request(BATTLE_START_URL, cookie, method="POST", json_data=payload)
    
    if not response:
        print("[对战] ❌ 获取对战信息失败")
        return None
    
    # 检查响应格式
    if response.get("code") != 0:
        print(f"[对战] ❌ 服务器返回错误: {response.get('message', '未知错误')}")
        print_json(response, "完整响应")
        return None
    
    data = response.get("data")
    if not data:
        print("[对战] ❌ 响应数据格式错误")
        print_json(response, "完整响应")
        return None
    
    print(f"[对战] ✅ 对战信息获取成功！")
    
    # 提取关键信息
    info = data.get("info", {})
    token = info.get("token", "")
    connector = info.get("connectorAddress", {})
    
    print(f"[对战] Token: {token[:50]}..." if len(token) > 50 else f"[对战] Token: {token}")
    print(f"[对战] 服务器: {connector.get('host', '')}:{connector.get('port', '')}")
    print(f"[对战] 角色ID: {data.get('role_id', '')}")
    print(f"[对战] 当前关卡: {data.get('current_level')}/{len(data.get('levels', []))}")
    
    return data


def purchase_equipage(cookie, game_id, equipage_id, current_level):
    """购买装备
    
    Args:
        cookie: 用户cookie
        game_id: 游戏ID
        equipage_id: 装备ID
        current_level: 当前关卡
        
    Returns:
        dict: 更新后的游戏数据，失败返回None
    """
    payload = {
        "game_id": game_id,
        "equipage_id": equipage_id,
        "current_level": current_level
    }
    
    response = make_request(SHOP_BUY_URL, cookie, method="POST", json_data=payload)
    
    if not response:
        print(f"[商店] ❌ 购买装备失败 (ID: {equipage_id})")
        return None
    
    # 检查响应格式
    if response.get("code") != 0:
        print(f"[商店] ❌ 购买失败: {response.get('message', '未知错误')}")
        return None
    
    data = response.get("data")
    if not data:
        print(f"[商店] ❌ 购买响应数据格式错误")
        return None
    
    coin_change = data.get("coin_change", 0)
    print(f"[商店] ✅ 购买成功！(装备ID: {equipage_id}, 花费: {abs(coin_change)}金币)")
    
    return data


def smart_purchase_equipages(cookie, game_info, deck_race_stats=None, preferred_race=None):
    """智能购买装备（基于牌库分析）
    
    Args:
        cookie: 用户cookie
        game_info: 游戏信息
        deck_race_stats: 牌库种族统计 {race: count}
        preferred_race: 优先种族ID
        
    Returns:
        dict: 更新后的游戏信息
    """
    from mini_game_data import get_game_data
    from mini_game_logic import rank_equipages_by_value
    
    game_data = get_game_data()
    game_id = game_info.get("game_id")
    current_level = game_info.get("current_level")
    max_equipage_cnt = game_info.get("max_equipage_cnt", 6)
    
    current_game_info = game_info
    total_purchased = 0
    
    # 获取当前状态
    coins = current_game_info.get("coins", 0)
    equipages = current_game_info.get("equipages", [])
    shop_equipages = current_game_info.get("shop_equipages", [])
    
    print(f"\n[商店] 💰 当前金币: {coins}")
    print(f"[商店] 🎲 装备槽位: {len(equipages)}/{max_equipage_cnt}")
    
    # 使用智能评估对装备排序
    if deck_race_stats and preferred_race:
        ranked_equipages = rank_equipages_by_value(shop_equipages, deck_race_stats, preferred_race, equipages)
        
        print(f"\n[商店] 📊 装备价值评估（按性价比排序）:")
        for idx, item in enumerate(ranked_equipages, 1):
            print(f"  {idx}. {item['equip_name']} - {item['price']}金币 | 价值:{item['value']:.1f} 性价比:{item['value_per_coin']:.2f}")
    else:
        # 没有牌库信息，使用默认策略（按价格）
        print(f"\n[商店] ⚠️ 无牌库分析数据，使用默认策略")
        ranked_equipages = []
        for item in shop_equipages:
            if item.get('status') == 0:
                equip_id = item.get('id')
                ranked_equipages.append({
                    'item': item,
                    'equip_id': equip_id,
                    'equip_name': game_data.get_equipage_name(equip_id),
                    'price': item.get('price'),
                    'value': item.get('price'),
                    'value_per_coin': 1.0
                })
        # 按价格从低到高排序
        ranked_equipages.sort(key=lambda x: x['price'])
    
    # 按优先级购买
    for ranked_item in ranked_equipages:
        item = ranked_item['item']
        equip_id = ranked_item['equip_id']
        price = ranked_item['price']
        value = ranked_item['value']
        
        # 更新当前状态
        current_coins = current_game_info.get("coins", 0)
        current_equipages = current_game_info.get("equipages", [])
        
        # 检查装备槽位
        if len(current_equipages) >= max_equipage_cnt:
            print(f"\n[商店] ⚠️ 装备槽位已满，停止购买")
            break
        
        # 检查金币
        if current_coins < price:
            print(f"[商店] ⚠️ 金币不足，跳过 {ranked_item['equip_name']} (需要{price}金币)")
            continue
        
        # 购买装备
        if deck_race_stats and preferred_race:
            print(f"\n[商店] 🛒 购买: {ranked_item['equip_name']} (价格:{price}金币, 价值:{value:.1f})...")
        else:
            print(f"\n[商店] 🛒 购买: {ranked_item['equip_name']} ({price}金币)...")
        
        result = purchase_equipage(cookie, game_id, equip_id, current_level)
        
        if result:
            current_game_info = result
            total_purchased += 1
        else:
            print(f"[商店] ⚠️ 购买失败")
    
    # 显示最终结果
    final_coins = current_game_info.get("coins", 0)
    final_equipages = current_game_info.get("equipages", [])
    
    print(f"\n[商店] 📊 购买总结:")
    print(f"  总购买数量: {total_purchased}")
    print(f"  剩余金币: {final_coins}")
    print(f"  当前装备: {len(final_equipages)}/{max_equipage_cnt}")
    
    return current_game_info


def complete_level(cookie, game_id, current_level):
    """完成当前关卡（商店购买结束后调用）
    
    Args:
        cookie: 用户cookie
        game_id: 游戏ID
        current_level: 当前关卡
        
    Returns:
        dict: 更新后的游戏数据，失败返回None
    """
    print(f"\n[游戏] 正在完成关卡 {current_level}...")
    
    payload = {
        "game_id": game_id,
        "current_level": current_level
    }
    
    response = make_request(LEVEL_COMPLETE_URL, cookie, method="POST", json_data=payload)
    
    if not response:
        print("[游戏] ❌ 完成关卡失败")
        return None
    
    # 检查响应格式
    if response.get("code") != 0:
        print(f"[游戏] ❌ 服务器返回错误: {response.get('message', '未知错误')}")
        return None
    
    data = response.get("data")
    if not data:
        print(f"[游戏] ❌ 响应数据格式错误")
        return None
    
    new_level = data.get("current_level")
    stage = data.get("stage")
    print(f"[游戏] ✅ 关卡完成！当前关卡: {new_level}, 阶段: {stage}")
    
    return data


def select_spoil_cards(cookie, game_info, game_metadata):
    """选择额外卡牌（AI自动决策）
    
    Args:
        cookie: 用户cookie
        game_info: 游戏信息
        game_metadata: 游戏元数据
        
    Returns:
        dict: 更新后的游戏信息，失败返回None
    """
    from mini_game_data import get_game_data
    from collections import Counter
    
    game_data = get_game_data()
    game_id = game_info.get("game_id")
    current_level = game_info.get("current_level")
    spoil_decks = game_info.get("spoil_decks", [])
    current_deck = game_info.get("deck", [])
    
    if not spoil_decks:
        print("\n[卡牌] ⚠️ 没有可选的卡牌组")
        return game_info
    
    print("\n" + "="*60)
    print("🎴 AI分析额外卡牌选择")
    print("="*60)
    
    # 分析当前套牌的种族分布
    deck_races = Counter()
    for card in current_deck:
        card_id = card.get("id")
        card_info = game_data.get_card(card_id)
        race = card_info.get("race", 0) if card_info else 0
        deck_races[race] += 1
    
    print("\n当前套牌种族分布:")
    race_names = {1: "鱼人", 2: "机械", 3: "野兽", 4: "龙", 6: "全部"}
    for race, count in deck_races.most_common():
        race_name = race_names.get(race, f"未知({race})")
        print(f"  • {race_name}: {count}张")
    
    # 评估每个卡牌组
    print("\n分析可选卡牌组:")
    best_score = -1
    best_deck_idx = 1
    
    for idx, deck in enumerate(spoil_decks, 1):
        deck_type = deck.get("type", 0)
        card_type = deck.get("card_type", 0)
        card_ids = deck.get("card_ids", [])
        
        type_text = "普通" if deck_type == 1 else "稀有" if deck_type == 2 else "史诗"
        card_type_text = race_names.get(card_type, f"未知({card_type})")
        
        # 计算得分
        score = 0
        
        # 基础分：根据稀有度
        score += deck_type * 10
        
        # 种族匹配分：如果和当前套牌主流种族匹配，加分
        if card_type in deck_races and deck_races[card_type] > 3:
            score += deck_races[card_type] * 5
            match_bonus = f" (+{deck_races[card_type]*5} 种族匹配)"
        else:
            match_bonus = ""
        
        # 卡牌质量分：统计高点数卡牌
        total_points = 0
        for card_id in card_ids:
            card_info = game_data.get_card(card_id)
            point = card_info.get("point", 0) if card_info else 0
            total_points += point
        avg_point = total_points / len(card_ids) if card_ids else 0
        score += avg_point
        
        print(f"\n  {idx}. [{type_text}] {card_type_text}卡牌组")
        print(f"     包含卡牌:")
        for card_id in card_ids:
            card_name = game_data.get_card_name(card_id)
            card_info = game_data.get_card(card_id)
            point = card_info.get("point", 0) if card_info else 0
            print(f"       • {card_name} (点数:{point})")
        print(f"     评分: {score:.1f}{match_bonus}")
        
        if score > best_score:
            best_score = score
            best_deck_idx = idx
    
    # AI决策：如果最高评分低于阈值(15分)，选择不要
    MIN_SCORE_THRESHOLD = 15
    
    if best_score < MIN_SCORE_THRESHOLD:
        print(f"\n[AI决策] 所有卡牌组评分过低（最高: {best_score:.1f} < {MIN_SCORE_THRESHOLD}），选择不要")
        best_deck_idx = -1
    else:
        print(f"\n[AI决策] 选择第 {best_deck_idx} 组卡牌（评分: {best_score:.1f}）")
    
    print("="*60)
    
    # 发送选择请求
    payload = {
        "game_id": game_id,
        "deck_id": best_deck_idx,
        "current_level": current_level
    }
    
    response = make_request(CARDS_SELECT_URL, cookie, method="POST", json_data=payload)
    
    if not response:
        print("[卡牌] ❌ 选择卡牌失败")
        return None
    
    if response.get("code") != 0:
        print(f"[卡牌] ❌ 服务器返回错误: {response.get('message', '未知错误')}")
        print_json(response, "完整响应")
        return None
    
    data = response.get("data")
    if not data:
        print(f"[卡牌] ❌ 响应数据格式错误")
        return None
    
    if best_deck_idx == -1:
        print(f"[卡牌] ✅ 已跳过卡牌选择")
    else:
        print(f"[卡牌] ✅ 卡牌选择成功！")
    return data


def fold_deck_cards(cookie, game_info, game_metadata):
    """弃掉套牌中的卡牌（0-3张）- AI自动决策
    
    Args:
        cookie: 用户cookie
        game_info: 游戏信息
        game_metadata: 游戏元数据
        
    Returns:
        dict: 更新后的游戏信息，失败返回None
    """
    from mini_game_data import get_game_data
    from collections import Counter
    
    game_data = get_game_data()
    game_id = game_info.get("game_id")
    current_level = game_info.get("current_level")
    deck = game_info.get("deck", [])
    
    if not deck:
        print("\n[弃牌] ⚠️ 套牌为空")
        return game_info
    
    print("\n" + "="*60)
    print("🗑️ AI分析弃牌决策")
    print("="*60)
    
    # 统计每张卡牌的信息
    card_analysis = []
    deck_races = Counter()
    
    for card in deck:
        card_id = card.get("id")
        card_info = game_data.get_card(card_id)
        race = card_info.get("race", 0) if card_info else 0
        point = card_info.get("point", 0) if card_info else 0
        
        card_analysis.append({
            "id": card_id,
            "name": game_data.get_card_name(card_id),
            "race": race,
            "point": point
        })
        deck_races[race] += 1
    
    # 找出主流种族（最多的种族）
    if deck_races:
        main_race, main_race_count = deck_races.most_common(1)[0]
    else:
        main_race, main_race_count = 0, 0
    
    race_names = {1: "鱼人", 2: "机械", 3: "野兽", 4: "龙", 6: "全部"}
    main_race_name = race_names.get(main_race, f"未知({main_race})")
    
    print(f"\n当前套牌分析:")
    print(f"  总卡牌数: {len(deck)}张")
    print(f"  主流种族: {main_race_name} ({main_race_count}张)")
    print(f"  种族分布:")
    for race, count in deck_races.most_common():
        race_name = race_names.get(race, f"未知({race})")
        print(f"    • {race_name}: {count}张")
    
    # 评估每张卡牌的价值
    print("\n评估卡牌价值:")
    card_scores = []
    
    for card_info in card_analysis:
        card_id = card_info["id"]
        name = card_info["name"]
        race = card_info["race"]
        point = card_info["point"]
        
        # 计算卡牌价值分数
        score = point  # 基础分：点数
        
        # 种族匹配加分
        if race == main_race:
            score += 20
            race_bonus = " (主流种族+20)"
        elif race == 6:  # 全部种族
            score += 10
            race_bonus = " (通配+10)"
        else:
            race_bonus = " (非主流)"
        
        card_scores.append({
            "id": card_id,
            "name": name,
            "race": race,
            "point": point,
            "score": score,
            "race_bonus": race_bonus
        })
    
    # 按价值排序（从低到高）
    card_scores.sort(key=lambda x: x["score"])
    
    # 显示评分
    for card in card_scores[:10]:  # 只显示前10张低价值卡牌
        race_name = race_names.get(card["race"], f"未知({card['race']})")
        print(f"  • {card['name']} - {race_name} - 点数:{card['point']} - 评分:{card['score']:.1f}{card['race_bonus']}")
    
    # AI决策：弃掉价值最低的0-3张牌
    # 策略：如果有明显的低价值牌（评分<20），最多弃3张
    cards_to_fold = []
    for card in card_scores:
        if card["score"] < 20 and len(cards_to_fold) < 3:
            cards_to_fold.append(card["id"])
    
    if cards_to_fold:
        print(f"\n[AI决策] 弃掉 {len(cards_to_fold)} 张低价值卡牌:")
        for card_id in cards_to_fold:
            card = next(c for c in card_scores if c["id"] == card_id)
            print(f"  • {card['name']} (评分:{card['score']:.1f})")
    else:
        print(f"\n[AI决策] 套牌价值均衡，不弃牌")
    
    print("="*60)
    
    # 发送弃牌请求
    payload = {
        "game_id": game_id,
        "card_ids": cards_to_fold,
        "current_level": current_level
    }
    
    response = make_request(CARDS_FOLD_URL, cookie, method="POST", json_data=payload)
    
    if not response:
        print("[弃牌] ❌ 弃牌失败")
        return None
    
    if response.get("code") != 0:
        print(f"[弃牌] ❌ 服务器返回错误: {response.get('message', '未知错误')}")
        print_json(response, "完整响应")
        return None
    
    data = response.get("data")
    if not data:
        print(f"[弃牌] ❌ 响应数据格式错误")
        return None
    
    if cards_to_fold:
        print(f"[弃牌] ✅ 已弃掉 {len(cards_to_fold)} 张卡牌")
    else:
        print(f"[弃牌] ✅ 未弃牌，继续游戏")
    
    return data


def handle_shop_purchases(cookie, game_info, game_metadata, deck_race_stats=None, preferred_race=None):
    """处理商店购买逻辑（智能购买基于牌库分析）
    
    Args:
        cookie: 用户cookie
        game_info: 游戏信息
        game_metadata: 游戏元数据
        deck_race_stats: 牌库种族统计 {race: count}
        preferred_race: 优先种族ID
        
    Returns:
        dict: 更新后的游戏信息
    """
    # 调用智能购买函数
    return smart_purchase_equipages(cookie, game_info, deck_race_stats, preferred_race)
    from mini_game_data import get_game_data
    
    game_data = get_game_data()
    game_id = game_info.get("game_id")
    current_level = game_info.get("current_level")
    max_equipage_cnt = game_info.get("max_equipage_cnt", 6)
    
    # 当前游戏状态
    current_game_info = game_info
    total_purchased = 0
    refresh_count = 0
    
    # 多轮购买循环
    while True:
        # 获取当前状态
        coins = current_game_info.get("coins", 0)
        equipages = current_game_info.get("equipages", [])
        shop_equipages = current_game_info.get("shop_equipages", [])
        refresh_price = current_game_info.get("refresh_price", 1)
        
        print(f"\n[商店] 💰 当前金币: {coins}")
        print(f"[商店] 🎲 装备槽位: {len(equipages)}/{max_equipage_cnt}")
        print(f"[商店] 🏪 商店装备 (第{refresh_count + 1}轮):")
        
        # 显示商店装备
        available_items = []
        for item in shop_equipages:
            equip_id = item.get("id")
            price = item.get("price")
            status = item.get("status")
            equip_name = game_data.get_equipage_name(equip_id)
            status_text = "已售" if status == 1 else "可购买"
            print(f"  • {equip_name} - {price}金币 ({status_text})")
            
            # 收集可购买的装备
            if status == 0:  # 可购买状态
                available_items.append(item)
        
        # 检查是否还能继续购买
        if len(equipages) >= max_equipage_cnt:
            print(f"\n[商店] ⚠️ 装备槽位已满，无法继续购买")
            break
        
        if not available_items:
            print(f"\n[商店] ⚠️ 没有可购买的装备")
            # TODO: 这里可以考虑刷新商店（后续实现）
            # if coins >= refresh_price and len(equipages) < max_equipage_cnt:
            #     刷新商店逻辑
            break
        
        # 本轮购买
        purchased_this_round = 0
        
        for item in available_items:
            equip_id = item.get("id")
            price = item.get("price")
            
            # 更新当前状态（每次购买后状态会更新）
            current_coins = current_game_info.get("coins", 0)
            current_equipages = current_game_info.get("equipages", [])
            
            # 检查金币是否足够
            if current_coins < price:
                print(f"[商店] ⚠️ 金币不足，无法购买 {game_data.get_equipage_name(equip_id)} (需要{price}金币)")
                continue
            
            # 检查装备槽位是否已满
            if len(current_equipages) >= max_equipage_cnt:
                print(f"[商店] ⚠️ 装备槽位已满，停止购买")
                break
            
            # 购买装备
            print(f"\n[商店] 🛒 正在购买: {game_data.get_equipage_name(equip_id)} (价格: {price}金币)...")
            result = purchase_equipage(cookie, game_id, equip_id, current_level)
            
            if result:
                current_game_info = result  # 更新游戏信息
                purchased_this_round += 1
                total_purchased += 1
            else:
                print(f"[商店] ⚠️ 购买失败，跳过")
        
        # 本轮购买结束，检查是否需要继续
        if purchased_this_round == 0:
            # 本轮没有购买任何装备
            print(f"\n[商店] 本轮未购买任何装备")
            
            # TODO: 刷新商店逻辑（后续实现）
            # 预留逻辑：检查是否需要刷新商店
            current_coins = current_game_info.get("coins", 0)
            current_equipages = current_game_info.get("equipages", [])
            
            # 如果还有金币且槽位未满，可以考虑刷新
            if current_coins >= refresh_price and len(current_equipages) < max_equipage_cnt:
                print(f"\n[商店] 💡 提示: 剩余{current_coins}金币，可刷新商店（刷新消耗{refresh_price}金币）")
                print(f"[商店] ⏭️ 刷新功能尚未实现，结束购买")
                # TODO: 这里调用刷新商店API
                # refresh_result = refresh_shop(cookie, game_id, current_level)
                # if refresh_result:
                #     current_game_info = refresh_result
                #     refresh_count += 1
                #     continue  # 继续下一轮购买
            
            break
        
        print(f"\n[商店] ✅ 第{refresh_count + 1}轮购买完成，本轮购买了 {purchased_this_round} 件装备")
        
        # 检查是否还有空间和金币继续
        current_coins = current_game_info.get("coins", 0)
        current_equipages = current_game_info.get("equipages", [])
        
        if len(current_equipages) >= max_equipage_cnt:
            print(f"[商店] 装备槽位已满，结束购买")
            break
        
        if current_coins <= 0:
            print(f"[商店] 金币不足，结束购买")
            break
    
    # 显示最终结果
    final_coins = current_game_info.get("coins", 0)
    final_equipages = current_game_info.get("equipages", [])
    
    print(f"\n[商店] 📊 购买总结:")
    print(f"[商店] 总购买数量: {total_purchased}")
    print(f"[商店] 刷新次数: {refresh_count}")
    print(f"[商店] 剩余金币: {final_coins}")
    print(f"[商店] 当前装备: {len(final_equipages)}/{max_equipage_cnt}")
    
    if len(final_equipages) > 0:
        print(f"[商店] 已装备列表:")
        for equip in final_equipages:
            equip_id = equip.get("id")
            equip_name = game_data.get_equipage_name(equip_id)
            print(f"  • {equip_name}")
    
    return current_game_info


def connect_websocket(battle_info):
    """连接到游戏WebSocket服务器
    
    Args:
        battle_info: 对战信息
        
    Returns:
        MiniGameWebSocket: WebSocket客户端实例
    """
    # 提取连接信息
    info = battle_info.get("info", {})
    connector = info.get("connectorAddress", {})
    
    host = connector.get("host", "")
    port = connector.get("port", 443)
    token = info.get("token", "")
    role_id = battle_info.get("role_id", "")
    
    if not host or not token or not role_id:
        print("[ws] ❌ 缺少必要的连接信息")
        return None
    
    # 创建并连接WebSocket，传入完整的battle_info
    ws_client = MiniGameWebSocket(host, port, token, role_id, battle_info)
    ws_client.connect()
    
    return ws_client


def main():
    """主函数"""
    print("\n" + "="*60)
    print("🎮 芬利的探险之旅 - 自动化工具")
    print("="*60)
    
    # 步骤1: 验证并获取cookie
    cookie = validate_and_get_cookie()
    if not cookie:
        print("\n[错误] Cookie验证失败，程序退出")
        sys.exit(1)
    
    print("\n[成功] ✅ Cookie验证通过")
    
    # 步骤2: 加载游戏数据文件
    game_metadata = load_game_data()
    
    # 步骤3: 获取游戏类型
    game_data = get_game_types(cookie)
    if not game_data:
        print("\n[错误] 获取游戏类型失败，程序退出")
        sys.exit(1)
    
    # 步骤4: 显示游戏类型信息
    display_game_types(game_data, game_metadata)
    
    # 步骤5: 用户选择游戏模式
    selected_type = select_game_mode(game_data, game_metadata)
    if not selected_type:
        print("\n[退出] 用户取消选择")
        return
    
    # 步骤6: 根据类型处理游戏启动
    selected_type_id = selected_type.get("type")
    
    game_info = None
    
    if selected_type_id == 1:
        # Type 1: 新手模式，直接开始或继续
        progress = selected_type.get("progress", 0)
        existing_game_id = selected_type.get("game_id", "")
        
        if progress > 0 and existing_game_id:
            # 游戏已开始，调用继续游戏接口
            print("\n[提示] 🔄 检测到进行中的游戏，正在继续...")
            game_info = continue_game(cookie, existing_game_id)
        else:
            # 开始新游戏
            print("\n[提示] 📚 新手模式，正在开始游戏...")
            
            # 从game_metadata中找到对应的trip_id
            trip_data = game_metadata.get("trip", {}) if game_metadata else {}
            trip_id = None
            
            for tid, trip_info in trip_data.items():
                if trip_info.get("type") == selected_type_id:
                    trip_id = trip_info.get("id")
                    break
            
            if not trip_id:
                print("[错误] ❌ 未找到对应的旅程ID")
                return
            
            # 开始游戏
            game_info = start_game(cookie, trip_id)
    
    elif selected_type_id == 2:
        # Type 2: 需要二次选择关卡
        print("\n[提示] 🗺️ 正在加载关卡列表...")
        
        # 获取关卡列表
        trips = get_trips_list(cookie, selected_type_id)
        if not trips:
            print("\n[错误] 获取关卡列表失败")
            return
        
        # 让用户选择关卡
        selected_trip = select_trip(trips, game_metadata)
        if not selected_trip:
            print("\n[退出] 用户取消选择")
            return
        
        # 检查是否有进行中的游戏（通过game_id判断）
        trip_id = selected_trip.get("trip_id")
        existing_game_id = selected_trip.get("game_id", "")
        
        if existing_game_id:
            # 游戏已开始，调用继续游戏接口
            print("\n[提示] 🔄 检测到进行中的游戏，正在继续...")
            game_info = continue_game(cookie, existing_game_id)
        else:
            # 选择英雄
            hero_id = select_hero(game_metadata)
            if not hero_id:
                print("\n[退出] 用户取消选择英雄")
                return
            
            # 开始新游戏
            print(f"\n[提示] 🎯 正在开始关卡...")
            game_info = start_game(cookie, trip_id, hero_id)
    
    else:
        print(f"\n[提示] ⚠️ 类型 {selected_type_id} 的功能开发中...")
        return
    
    if not game_info:
        print("\n[错误] 游戏启动失败")
        return
    
    # 游戏循环：持续进行游戏直到完成所有关卡
    while True:
            # 获取对战信息
            game_id = game_info.get("game_id")
            if not game_id:
                print("\n[错误] ❌ 未获取到游戏ID")
                break
            
            # 检查stage，如果是商店阶段(stage=2)，先购买装备再完成关卡
            stage = game_info.get("stage", 0)
            if stage == 2:
                print(f"\n[游戏] 🏪 当前在商店阶段...")
                
                # 从game_info获取牌库统计信息（在start_game/continue_game时已分析）
                deck_race_stats = game_info.get('deck_race_stats')
                preferred_race = game_info.get('preferred_race')
                
                # 处理商店购买（传入牌库统计）
                game_info = handle_shop_purchases(cookie, game_info, game_metadata, deck_race_stats, preferred_race)
                
                # 购买完成后，调用完成关卡接口进入下一关
                print(f"\n[游戏] ⏭️ 商店阶段完成，准备进入下一关...")
                current_level = game_info.get("current_level")
                complete_result = complete_level(cookie, game_id, current_level)
                if not complete_result:
                    print("\n[错误] 完成关卡失败")
                    break
                
                # 完成关卡后，重新调用continue_game获取最新游戏状态
                print(f"\n[游戏] 正在获取最新游戏状态...")
                game_info = continue_game(cookie, game_id)
                if not game_info:
                    print("\n[游戏] 所有关卡已完成！")
                    break
                continue  # 重新检查stage
            
            # 如果是选择卡牌阶段(stage=3)，选择额外卡牌
            if stage == 3:
                print(f"\n[游戏] 🎴 当前在卡牌选择阶段...")
                
                # 处理卡牌选择
                game_info = select_spoil_cards(cookie, game_info, game_metadata)
                if not game_info:
                    print("\n[错误] 卡牌选择失败")
                    break
                continue  # 重新检查stage
            
            # 如果是弃牌阶段(stage=4)，可以弃掉0-3张牌
            if stage == 4:
                print(f"\n[游戏] 🗑️ 当前在弃牌阶段...")
                
                # 处理弃牌
                game_info = fold_deck_cards(cookie, game_info, game_metadata)
                if not game_info:
                    print("\n[错误] 弃牌失败")
                    break
                continue  # 重新检查stage
            
            # 战斗阶段，获取对战信息
            current_level = game_info.get("current_level", 0)
            battle_info = get_battle_info(cookie, game_id)
            if not battle_info:
                print("\n[错误] 获取对战信息失败")
                break
            
            # 连接WebSocket进行战斗
            print("\n[ws] 🔗 正在连接到游戏服务器...")
            ws_client = connect_websocket(battle_info)
            if not ws_client:
                print("\n[错误] WebSocket连接失败")
                break
            
            # 等待WebSocket连接（战斗结束会自动断开）
            try:
                ws_client.wait()
                
                # 检查是否因为KICK包断开
                if ws_client.kicked_by_server:
                    print("\n[游戏] 🛑 检测到服务器KICK，停止游戏流程")
                    break
                
                print("\n[游戏] ✅ 战斗完成")
                
                # 发送结算请求（需要room_id）
                room_id = ws_client.battle_info.get('settle_room_id')
                if room_id:
                    settle_data = settle_game(cookie, game_id, current_level, room_id)
                    if not settle_data:
                        print("\n[游戏] ❌ 结算失败，停止游戏")
                        break
                    
                    # 检查result字段：2表示关卡结束，回到关卡选择界面
                    result = settle_data.get('result', 0)
                    if result == 2:
                        print("\n[游戏] 🎊 当前关卡已完成，回到关卡选择界面")
                        # 重新获取游戏类型和选择关卡
                        game_data = get_game_types(cookie)
                        if not game_data:
                            print("\n[错误] 获取游戏类型失败")
                            break
                        display_game_types(game_data, game_metadata)
                        selected_type = select_game_mode(game_data, game_metadata)
                        if not selected_type:
                            print("\n[退出] 用户取消选择")
                            break
                        
                        # 重新根据类型启动游戏
                        new_type_id = selected_type.get("type")
                        
                        if new_type_id == 1:
                            # Type 1: 直接开始
                            trip_data = game_metadata.get("trip", {}) if game_metadata else {}
                            trip_id = None
                            for tid, trip_info in trip_data.items():
                                if trip_info.get("type") == new_type_id:
                                    trip_id = trip_info.get("id")
                                    break
                            if trip_id:
                                game_info = start_game(cookie, trip_id)
                            else:
                                print("[错误] ❌ 未找到对应的旅程ID")
                                break
                        
                        elif new_type_id == 2:
                            # Type 2: 二次选择关卡和英雄
                            trips = get_trips_list(cookie, new_type_id)
                            if trips:
                                selected_trip = select_trip(trips, game_metadata)
                                if selected_trip:
                                    trip_id = selected_trip.get("trip_id")
                                    # 选择英雄
                                    hero_id = select_hero(game_metadata)
                                    if hero_id:
                                        game_info = start_game(cookie, trip_id, hero_id)
                                    else:
                                        break
                                else:
                                    break
                            else:
                                break
                        else:
                            print(f"[提示] ⚠️ 类型 {new_type_id} 的功能开发中...")
                            break
                        
                        if not game_info:
                            break
                        continue  # 重新进入游戏循环
                else:
                    print("\n[游戏] ⚠️ 未获取到room_id，无法结算")
                    break
                
                print("\n[游戏] 正在准备下一关...")
                
                # 战斗结束后，重新获取游戏状态
                game_info = continue_game(cookie, game_id)
                if not game_info:
                    print("\n[游戏] 所有关卡已完成！")
                    break
                
                # 检查是否还有未完成的关卡
                current_level = game_info.get("current_level", 0)
                levels = game_info.get("levels", [])
                if current_level >= len(levels):
                    print(f"\n[游戏] 🎊 恭喜！所有关卡已完成！({current_level}/{len(levels)})")
                    break
                
                print(f"\n[游戏] 📍 继续下一关 ({current_level}/{len(levels)})...")
                
            except KeyboardInterrupt:
                print("\n[退出] 用户中断")
                ws_client.disconnect()
                break


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n[退出] 用户中断程序")
        sys.exit(0)
    except Exception as e:
        print(f"\n[错误] 程序异常: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
mini-game游戏数据辅助类
用于加载和查询mini-game-data.json中的游戏数据
"""
import json
import os


class GameData:
    """游戏数据辅助类"""
    
    # 种族常量
    RACE_BEAST = 1      # 野兽
    RACE_MURLOC = 2     # 鱼人
    RACE_DRAGON = 3     # 龙
    RACE_MECH = 4       # 机械
    RACE_ALL_1 = 5      # 万能
    RACE_ALL_2 = 6      # 万能
    
    RACE_NAMES = {
        1: "野兽",
        2: "鱼人",
        3: "龙",
        4: "机械",
        5: "万能",
        6: "万能"
    }
    
    def __init__(self, data_file="mini-game-data.json"):
        """初始化游戏数据
        
        Args:
            data_file: 数据文件路径
        """
        self.data_file = data_file
        self.data = None
        self._load_data()
    
    def _load_data(self):
        """加载JSON数据"""
        try:
            with open(self.data_file, 'r', encoding='utf-8') as f:
                self.data = json.load(f)
            # print(f"[GameData] ✅ 加载游戏数据成功 (version={self.data.get('version')})")
        except Exception as e:
            print(f"[GameData] ❌ 加载游戏数据失败: {e}")
            self.data = {}
    
    # ========== 怪物相关 ==========
    
    def get_monster(self, monster_id):
        """获取怪物信息
        
        Args:
            monster_id: 怪物ID
            
        Returns:
            dict: 怪物信息，如果不存在返回None
        """
        if not self.data:
            return None
        
        monsters = self.data.get("monster", {})
        return monsters.get(str(monster_id))
    
    def get_monster_name(self, monster_id):
        """获取怪物名称
        
        Args:
            monster_id: 怪物ID
            
        Returns:
            str: 怪物名称，如果不存在返回"未知怪物"
        """
        monster = self.get_monster(monster_id)
        if monster:
            return monster.get("name", f"怪物{monster_id}")
        return f"未知怪物({monster_id})"
    
    def get_monster_abilities(self, monster_id):
        """获取怪物能力列表
        
        Args:
            monster_id: 怪物ID
            
        Returns:
            list: 能力ID列表
        """
        monster = self.get_monster(monster_id)
        if monster:
            return monster.get("abilities", [])
        return []
    
    def format_monster(self, monster_id, hp=None):
        """格式化显示怪物信息
        
        Args:
            monster_id: 怪物ID
            hp: 当前HP（可选）
            
        Returns:
            str: 格式化的怪物信息
        """
        monster = self.get_monster(monster_id)
        if not monster:
            return f"未知怪物({monster_id})"
        
        name = monster.get("name", "未知")
        attack = monster.get("attack", 0)
        multiply = monster.get("multiply", 1)
        abilities = monster.get("abilities", [])
        
        result = f"{name}"
        if hp is not None:
            result += f" HP:{hp}"
        result += f" 攻击:{attack} 倍率:×{multiply}"
        
        if abilities:
            ability_names = [self.get_ability_name(aid) for aid in abilities]
            result += f" 能力:[{', '.join(ability_names)}]"
        
        return result
    
    # ========== 能力相关 ==========
    
    def get_ability(self, ability_id):
        """获取能力信息
        
        Args:
            ability_id: 能力ID
            
        Returns:
            dict: 能力信息，如果不存在返回None
        """
        if not self.data:
            return None
        
        abilities = self.data.get("ability", {})
        return abilities.get(str(ability_id))
    
    def get_ability_name(self, ability_id):
        """获取能力名称
        
        Args:
            ability_id: 能力ID或能力字典对象
            
        Returns:
            str: 能力名称
        """
        # 如果传入的是字典（带id的能力对象），提取id
        if isinstance(ability_id, dict):
            ability_id = ability_id.get('id')
        
        ability = self.get_ability(ability_id)
        if ability:
            return ability.get("name", f"能力{ability_id}")
        return f"未知能力({ability_id})"
    
    def get_ability_desc(self, ability_id):
        """获取能力描述
        
        Args:
            ability_id: 能力ID或能力字典对象
            
        Returns:
            str: 能力描述
        """
        # 如果传入的是字典（带id的能力对象），提取id
        if isinstance(ability_id, dict):
            ability_id = ability_id.get('id')
        
        ability = self.get_ability(ability_id)
        if ability:
            return ability.get("desc", "")
        return ""
    
    # ========== 卡牌相关 ==========
    
    def get_card(self, card_id):
        """获取卡牌信息
        
        Args:
            card_id: 卡牌ID
            
        Returns:
            dict: 卡牌信息，如果不存在返回None
        """
        if not self.data:
            return None
        
        cards = self.data.get("card", {})
        return cards.get(str(card_id))
    
    def get_card_name(self, card_id):
        """获取卡牌名称
        
        Args:
            card_id: 卡牌ID
            
        Returns:
            str: 卡牌名称
        """
        card = self.get_card(card_id)
        if card:
            return card.get("name", f"卡牌{card_id}")
        return f"未知卡牌({card_id})"
    
    def get_race_name(self, race_id):
        """获取种族名称
        
        Args:
            race_id: 种族ID
            
        Returns:
            str: 种族名称
        """
        return self.RACE_NAMES.get(race_id, f"未知种族({race_id})")
    
    def format_card(self, card_id=None, card_data=None):
        """格式化显示卡牌信息
        
        Args:
            card_id: 卡牌ID（与card_data二选一）
            card_data: 卡牌数据字典（与card_id二选一）
            
        Returns:
            str: 格式化的卡牌信息
        """
        if card_data:
            card_id = card_data.get("id")
            name = self.get_card_name(card_id)
            race = card_data.get("race", 0)
            point = card_data.get("point", 0)
        else:
            card = self.get_card(card_id)
            if not card:
                return f"未知卡牌({card_id})"
            name = card.get("name", "未知")
            race = card.get("race", 0)
            point = card.get("point", 0)
        
        race_name = self.get_race_name(race)
        return f"{name}({race_name}/{point}点)"
    
    # ========== 牌型相关 ==========
    
    def get_pattern(self, pattern_id):
        """获取牌型信息
        
        Args:
            pattern_id: 牌型ID
            
        Returns:
            dict: 牌型信息，如果不存在返回None
        """
        if not self.data:
            return None
        
        patterns = self.data.get("pattern", {})
        return patterns.get(str(pattern_id))
    
    def get_pattern_name(self, pattern_id):
        """获取牌型名称
        
        Args:
            pattern_id: 牌型ID
            
        Returns:
            str: 牌型名称
        """
        pattern = self.get_pattern(pattern_id)
        if pattern:
            return pattern.get("name", f"牌型{pattern_id}")
        return f"未知牌型({pattern_id})"
    
    def format_pattern(self, pattern_id):
        """格式化显示牌型信息
        
        Args:
            pattern_id: 牌型ID
            
        Returns:
            str: 格式化的牌型信息
        """
        pattern = self.get_pattern(pattern_id)
        if not pattern:
            return f"未知牌型({pattern_id})"
        
        name = pattern.get("name", "未知")
        multiply = pattern.get("multiply", 1)
        add = pattern.get("add", 0)
        
        return f"{name}(×{multiply} +{add})"
    
    def get_all_patterns(self):
        """获取所有牌型信息
        
        Returns:
            dict: 所有牌型，key为pattern_id
        """
        if not self.data:
            return {}
        return self.data.get("pattern", {})
    
    # ========== 英雄相关 ==========
    
    def get_hero(self, hero_id):
        """获取英雄信息
        
        Args:
            hero_id: 英雄ID
            
        Returns:
            dict: 英雄信息，如果不存在返回None
        """
        if not self.data:
            return None
        
        heroes = self.data.get("hero", {})
        return heroes.get(str(hero_id))
    
    def get_hero_name(self, hero_id):
        """获取英雄名称
        
        Args:
            hero_id: 英雄ID
            
        Returns:
            str: 英雄名称
        """
        hero = self.get_hero(hero_id)
        if hero:
            return hero.get("name", f"英雄{hero_id}")
        return f"未知英雄({hero_id})"
    
    def get_hero_preferred_race(self, hero_id):
        """获取英雄偏好的种族（根据技能描述）
        
        Args:
            hero_id: 英雄ID
            
        Returns:
            int: 偏好种族ID，如果无偏好返回None
                1=野兽, 2=鱼人, 3=龙, 4=机械
        """
        # 英雄种族偏好映射（基于技能描述）
        hero_race_preference = {
            20001: 2,  # 芬利：鱼人牌更多
            20002: 4,  # 伊莉斯：机械牌更多
            20003: 1,  # 布莱恩：野兽牌更多
            20004: 3,  # 雷诺：龙牌更多
            20005: None  # 拉法姆：完美平衡，无偏好
        }
        return hero_race_preference.get(hero_id)
    
    def get_hero_strategy_desc(self, hero_id):
        """获取英雄推荐策略描述
        
        Args:
            hero_id: 英雄ID
            
        Returns:
            str: 策略描述
        """
        preferred_race = self.get_hero_preferred_race(hero_id)
        if preferred_race is None:
            return "平衡策略，灵活应对"
        
        race_name = self.RACE_NAMES.get(preferred_race, "未知")
        return f"优先{race_name}同花策略"
    
    def format_hero(self, hero_id, hp=None, power=None):
        """格式化显示英雄信息
        
        Args:
            hero_id: 英雄ID
            hp: 当前HP（可选）
            power: 当前能量（可选）
            
        Returns:
            str: 格式化的英雄信息
        """
        hero = self.get_hero(hero_id)
        if not hero:
            return f"未知英雄({hero_id})"
        
        name = hero.get("name", "未知")
        max_hp = hero.get("hp", 20)
        max_power = hero.get("power", 3)
        coin = hero.get("coin", 0)
        
        result = f"{name}"
        if hp is not None:
            result += f" HP:{hp}/{max_hp}"
        else:
            result += f" HP:{max_hp}"
        
        if power is not None:
            result += f" 能量:{power}/{max_power}"
        else:
            result += f" 能量:{max_power}"
        
        if coin > 0:
            result += f" 金币:{coin}"
        
        return result
    
    # ========== 装备相关 ==========
    
    def get_equipage(self, equipage_id):
        """获取装备信息
        
        Args:
            equipage_id: 装备ID
            
        Returns:
            dict: 装备信息，如果不存在返回None
        """
        if not self.data:
            return None
        
        equipages = self.data.get("equipage", {})
        return equipages.get(str(equipage_id))
    
    def get_equipage_name(self, equipage_id):
        """获取装备名称
        
        Args:
            equipage_id: 装备ID
            
        Returns:
            str: 装备名称
        """
        equipage = self.get_equipage(equipage_id)
        if equipage:
            return equipage.get("name", f"装备{equipage_id}")
        return f"未知装备({equipage_id})"
    
    def format_equipage(self, equipage_id):
        """格式化显示装备信息
        
        Args:
            equipage_id: 装备ID
            
        Returns:
            str: 格式化的装备信息
        """
        equipage = self.get_equipage(equipage_id)
        if not equipage:
            return f"未知装备({equipage_id})"
        
        name = equipage.get("name", "未知")
        desc = equipage.get("desc", "")
        equipage_type = equipage.get("type", 0)
        race = equipage.get("race", 0)
        price = equipage.get("price", 0)
        
        type_name = "主动" if equipage_type == 1 else "被动"
        race_name = self.get_race_name(race)
        
        return f"{name}[{type_name}/{race_name}] {desc} (价格:{price}金币)"
    
    # ========== 旅程相关 ==========
    
    def get_trip(self, trip_id):
        """获取旅程信息
        
        Args:
            trip_id: 旅程ID
            
        Returns:
            dict: 旅程信息，如果不存在返回None
        """
        if not self.data:
            return None
        
        trips = self.data.get("trip", {})
        return trips.get(str(trip_id))
    
    def get_trip_name(self, trip_id):
        """获取旅程名称
        
        Args:
            trip_id: 旅程ID
            
        Returns:
            str: 旅程名称
        """
        trip = self.get_trip(trip_id)
        if trip:
            return trip.get("name", f"旅程{trip_id}")
        return f"未知旅程({trip_id})"


# 全局单例
_game_data_instance = None


def get_game_data(data_file="mini-game-data.json"):
    """获取游戏数据单例
    
    Args:
        data_file: 数据文件路径
        
    Returns:
        GameData: 游戏数据实例
    """
    global _game_data_instance
    if _game_data_instance is None:
        _game_data_instance = GameData(data_file)
    return _game_data_instance


if __name__ == "__main__":
    # 测试代码
    gd = get_game_data()
    
    print("\n=== 测试怪物信息 ===")
    print(gd.format_monster(50009, hp=3000))
    print(gd.format_monster(50012, hp=2500))
    
    print("\n=== 测试能力信息 ===")
    print(f"能力60005: {gd.get_ability_name(60005)} - {gd.get_ability_desc(60005)}")
    print(f"能力60008: {gd.get_ability_name(60008)} - {gd.get_ability_desc(60008)}")
    
    print("\n=== 测试卡牌信息 ===")
    print(gd.format_card(30003))
    print(gd.format_card(30025))
    
    print("\n=== 测试牌型信息 ===")
    print(gd.format_pattern(40001))
    print(gd.format_pattern(40008))
    print(gd.format_pattern(40012))
    
    print("\n=== 测试英雄信息 ===")
    print(gd.format_hero(20001, hp=18, power=3))
    print(gd.format_hero(20002, hp=20, power=2))
    
    print("\n=== 测试装备信息 ===")
    print(gd.format_equipage(70001))
    print(gd.format_equipage(70017))


def analyze_deck_composition(deck):
    """全面分析牌库组成：种族、点数、牌型潜力
    
    Args:
        deck: 完整牌库列表
        
    Returns:
        dict: 完整的牌库分析数据
            - race_stats: 种族统计字典 {race: count}
            - point_stats: 点数统计字典 {point: count}
            - preferred_race: 数量最多的种族ID
            - pattern_potential: 各牌型潜力评分 {pattern_name: score}
            - optimal_strategy: 推荐的最优策略
            - max_damage_pattern: 最高伤害潜力的牌型
    """
    from collections import Counter
    
    if not deck:
        return {
            'race_stats': {},
            'point_stats': {},
            'preferred_race': None,
            'pattern_potential': {},
            'optimal_strategy': 'unknown',
            'max_damage_pattern': None
        }
    
    # 统计种族分布（排除万能牌 race=5,6）
    race_counts = Counter()
    point_counts = Counter()
    
    for card in deck:
        race = card.get('race')
        point = card.get('point')
        
        if race not in [5, 6, None]:  # 排除万能牌和None
            race_counts[race] += 1
        if point is not None:  # 排除None
            point_counts[point] += 1
    
    race_stats = dict(race_counts)
    point_stats = dict(point_counts)
    total_cards = len(deck)
    
    # 找出数量最多的种族
    preferred_race = race_counts.most_common(1)[0][0] if race_counts else None
    
    # 分析各牌型潜力（0-100分）
    pattern_potential = {}
    
    # 1. 同花系列（基于种族集中度）
    if preferred_race and preferred_race in race_stats:
        race_ratio = race_stats[preferred_race] / total_cards
        pattern_potential['同花'] = min(100, int(race_ratio * 150))  # >66%即满分
        pattern_potential['同花顺'] = min(100, int(race_ratio * 100)) if _has_straight_potential(point_counts) else 0
        pattern_potential['同花葫芦'] = min(100, int(race_ratio * 120)) if _has_fullhouse_potential(point_counts) else 0
        pattern_potential['同花五条'] = min(100, int(race_ratio * 100)) if _has_five_of_kind_potential(point_counts) else 0
    else:
        pattern_potential['同花'] = 0
        pattern_potential['同花顺'] = 0
        pattern_potential['同花葫芦'] = 0
        pattern_potential['同花五条'] = 0
    
    # 2. 顺子系列（基于点数连续性）
    straight_score = _calculate_straight_potential(point_counts)
    pattern_potential['顺子'] = straight_score
    
    # 3. 对子系列（基于点数重复）
    max_point_count = max(point_counts.values()) if point_counts else 0
    pattern_potential['对子'] = min(100, max_point_count * 20)
    pattern_potential['两对'] = min(100, len([c for c in point_counts.values() if c >= 2]) * 25)
    pattern_potential['三条'] = min(100, max_point_count * 15) if max_point_count >= 3 else 0
    pattern_potential['葫芦'] = min(100, max_point_count * 12) if _has_fullhouse_potential(point_counts) else 0
    pattern_potential['四条'] = min(100, max_point_count * 10) if max_point_count >= 4 else 0
    pattern_potential['五条'] = min(100, max_point_count * 8) if max_point_count >= 5 else 0
    
    # 确定最优策略（优先高倍率牌型）
    # 牌型伤害系数：同花五条×9, 五条×8, 同花顺×8, 四条×7, 同花葫芦×6, 葫芦×4, 同花×4, 顺子×4
    pattern_damage_multiplier = {
        '同花五条': 9,
        '五条': 8,
        '同花顺': 8,
        '四条': 7,
        '同花葫芦': 6,
        '葫芦': 4,
        '同花': 4,
        '顺子': 4,
        '三条': 3,
        '两对': 2,
        '对子': 2
    }
    
    # 计算期望伤害分数 = 潜力分数 × 伤害倍率
    pattern_scores = {}
    for pattern, potential in pattern_potential.items():
        if pattern in pattern_damage_multiplier:
            multiplier = pattern_damage_multiplier[pattern]
            pattern_scores[pattern] = potential * multiplier
    
    # 找出最高伤害潜力的牌型
    max_damage_pattern = max(pattern_scores.items(), key=lambda x: x[1])[0] if pattern_scores else '同花'
    
    # 打印分析结果
    race_names = {1: "野兽", 2: "鱼人", 3: "龙", 4: "机械"}
    print(f"\n[游戏] 🎴 ========== 牌库深度分析 ========== ")
    print(f"[游戏] 📊 种族分布:")
    for race, count in sorted(race_counts.items(), key=lambda x: -x[1]):
        race_name = race_names.get(race, f"种族{race}")
        percentage = count / total_cards * 100
        print(f"       {race_name}: {count}张 ({percentage:.1f}%)")
    
    print(f"\n[游戏] 🎯 点数分布:")
    for point in sorted([p for p in point_counts.keys() if p is not None]):
        count = point_counts[point]
        bar = '█' * min(count, 10)
        print(f"       点数{point:2d}: {bar} {count}张")
    
    print(f"\n[游戏] 💎 牌型潜力分析（0-100分）:")
    # 按期望伤害排序
    sorted_patterns = sorted(pattern_scores.items(), key=lambda x: -x[1])
    for pattern, score in sorted_patterns[:5]:  # 只显示前5个
        potential = pattern_potential[pattern]
        multiplier = pattern_damage_multiplier[pattern]
        print(f"       {pattern:8s}: 潜力{potential:3d}分 × 倍率×{multiplier} = 期望{score:.0f}")
    
    print(f"\n[游戏] 🔥 最优策略: 目标打出【{max_damage_pattern}】（最高期望伤害）")
    print(f"[游戏] " + "="*45)
    
    return {
        'race_stats': race_stats,
        'point_stats': point_stats,
        'preferred_race': preferred_race,
        'pattern_potential': pattern_potential,
        'optimal_strategy': max_damage_pattern,
        'max_damage_pattern': max_damage_pattern,
        'pattern_scores': pattern_scores
    }


def _has_straight_potential(point_counts):
    """检查是否有顺子潜力（至少3个连续点数）"""
    points = sorted(point_counts.keys())
    consecutive = 1
    for i in range(len(points) - 1):
        if points[i+1] == points[i] + 1:
            consecutive += 1
            if consecutive >= 3:
                return True
        else:
            consecutive = 1
    return False


def _has_fullhouse_potential(point_counts):
    """检查是否有葫芦潜力（至少有一个3张+一个2张，或两个2张以上）"""
    counts = sorted(point_counts.values(), reverse=True)
    if len(counts) >= 2:
        return counts[0] >= 3 and counts[1] >= 2
    return False


def _has_five_of_kind_potential(point_counts):
    """检查是否有五条潜力（至少有一个点数4张或以上）"""
    return max(point_counts.values()) >= 4 if point_counts else False


def _calculate_straight_potential(point_counts):
    """计算顺子潜力分数（0-100）"""
    if not point_counts:
        return 0
    
    points = sorted(point_counts.keys())
    max_consecutive = 1
    current_consecutive = 1
    
    for i in range(len(points) - 1):
        if points[i+1] == points[i] + 1:
            current_consecutive += 1
            max_consecutive = max(max_consecutive, current_consecutive)
        else:
            current_consecutive = 1
    
    # 5个连续=100分，4个=80分，3个=60分
    if max_consecutive >= 5:
        return 100
    elif max_consecutive == 4:
        return 80
    elif max_consecutive == 3:
        return 60
    else:
        return max_consecutive * 15


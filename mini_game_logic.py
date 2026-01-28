#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
mini-game 游戏逻辑模块
负责游戏AI决策、卡牌选择、战斗策略等
基于德州扑克牌型的卡牌游戏
"""
from collections import Counter
from itertools import combinations


class PatternRecognizer:
    """牌型识别器"""
    
    # 牌型ID常量（与游戏数据和mini_equipage_rules.py保持一致）
    PATTERN_FLUSH_FIVE = 40001    # 同花五条 ×9 +120
    PATTERN_FLUSH_FULL = 40002    # 同花葫芦 ×6 +100
    PATTERN_FIVE = 40003          # 五条 ×8 +90
    PATTERN_STRAIGHT_FLUSH = 40004 # 同花顺 ×8 +80
    PATTERN_FOUR = 40005          # 四条 ×7 +70
    PATTERN_FULL_HOUSE = 40006    # 葫芦 ×4 +60
    PATTERN_FLUSH = 40007         # 同花 ×4 +50
    PATTERN_STRAIGHT = 40008      # 顺子 ×4 +40
    PATTERN_THREE = 40009         # 三连 ×3 +30
    PATTERN_TWO_PAIR = 40010      # 两对 ×2 +20
    PATTERN_PAIR = 40011          # 对子 ×2 +20
    PATTERN_HIGH = 40012          # 高牌 ×1 +10
    
    @staticmethod
    def recognize_pattern(cards):
        """识别牌型
        
        Args:
            cards: 卡牌列表（1-5张），每张卡包含 {id, race, point, index}
        
        Returns:
            int: 牌型ID
        """
        if not cards or len(cards) == 0:
            return PatternRecognizer.PATTERN_HIGH
        
        num_cards = len(cards)
        points = [c['point'] for c in cards]
        races = [c['race'] for c in cards]
        
        # 统计点数和种族
        point_counter = Counter(points)
        race_counter = Counter(races)
        
        # 判断是否同花（所有牌种族相同）
        is_flush = len(race_counter) == 1
        
        # 判断是否顺子（点数连续）
        is_straight = False
        if num_cards == 5:
            sorted_points = sorted(points)
            is_straight = all(sorted_points[i] + 1 == sorted_points[i+1] for i in range(4))
        
        # 获取点数频率（按出现次数排序）
        point_counts = sorted(point_counter.values(), reverse=True)
        
        # 5张牌的特殊牌型
        if num_cards == 5:
            # 同花五条：5张牌点数相同且种族相同
            if point_counts == [5] and is_flush:
                return PatternRecognizer.PATTERN_FLUSH_FIVE
            
            # 同花葫芦：3+2且同花
            if point_counts == [3, 2] and is_flush:
                return PatternRecognizer.PATTERN_FLUSH_FULL
            
            # 五条：5张牌点数相同
            if point_counts == [5]:
                return PatternRecognizer.PATTERN_FIVE
            
            # 同花顺：同花+顺子
            if is_flush and is_straight:
                return PatternRecognizer.PATTERN_STRAIGHT_FLUSH
            
            # 四条：至少4张点数相同
            if point_counts[0] >= 4:
                return PatternRecognizer.PATTERN_FOUR
            
            # 葫芦：3+2
            if point_counts == [3, 2]:
                return PatternRecognizer.PATTERN_FULL_HOUSE
            
            # 同花：种族相同
            if is_flush:
                return PatternRecognizer.PATTERN_FLUSH
            
            # 顺子：点数连续
            if is_straight:
                return PatternRecognizer.PATTERN_STRAIGHT
        
        # 通用牌型（1-5张）
        # 四条（4张或5张牌可能）
        if point_counts[0] >= 4:
            return PatternRecognizer.PATTERN_FOUR
        
        # 三连：至少3张点数相同
        if point_counts[0] >= 3:
            return PatternRecognizer.PATTERN_THREE
        
        # 两对：至少2个对子
        if len([c for c in point_counts if c >= 2]) >= 2:
            return PatternRecognizer.PATTERN_TWO_PAIR
        
        # 对子：至少2张点数相同
        if point_counts[0] >= 2:
            return PatternRecognizer.PATTERN_PAIR
        
        # 高牌：不满足任何牌型
        return PatternRecognizer.PATTERN_HIGH
    
    @staticmethod
    def calculate_damage(cards, pattern_id, patterns_data, equipages=None):
        """计算伤害值（考虑装备加成）
        
        Args:
            cards: 卡牌列表
            pattern_id: 牌型ID
            patterns_data: 牌型数据字典（从game_state['patterns']获取）
            equipages: 装备列表（从game_state['hero']['equipages']获取）
        
        Returns:
            int: 伤害值
        """
        if not cards:
            return 0
        
        # 获取牌型数据
        pattern = patterns_data.get(str(pattern_id))
        if not pattern:
            # 默认值
            multiply = 1
            add = 0
        else:
            multiply = pattern.get('multiply', 1)
            add = pattern.get('add', 0)
        
        # 计算装备倍率加成（根据条件判断）
        equipage_multiply = 0
        equipage_details = []
        if equipages:
            from mini_game_data import get_game_data
            from mini_equipage_rules import get_equipage_bonus, get_equipage_description
            
            game_data = get_game_data()
            
            for equip in equipages:
                equip_id = equip.get('id') if isinstance(equip, dict) else equip
                equip_data = game_data.get_equipage(equip_id)
                
                if equip_data:
                    equip_name = equip_data.get('name', f'装备{equip_id}')
                    
                    # 使用装备规则系统判断是否生效
                    equip_bonus = get_equipage_bonus(equip_id, pattern_id, cards)
                    
                    if equip_bonus > 0:
                        equipage_multiply += equip_bonus
                        condition_desc = get_equipage_description(equip_id)
                        equipage_details.append(f"{equip_name}[{condition_desc}](+{equip_bonus})")
        
        # 总倍率 = 牌型倍率 + 装备倍率
        total_multiply = multiply + equipage_multiply
        
        # 计算点数总和
        total_points = sum(c['point'] for c in cards)
        
        # 伤害 = (点数总和 + 牌型加成) × 总倍率
        damage = (total_points + add) * total_multiply
        
        return damage


class GameAI:
    """游戏AI决策类"""
    
    def __init__(self):
        """初始化游戏AI"""
        self.current_round = 0
        self.pattern_recognizer = PatternRecognizer()
    
    def decide_next_action(self, game_state, deck_analysis=None):
        """决定下一步行动（基于牌库分析的最优策略）
        
        Args:
            game_state: 游戏状态字典，包含：
                - monster: 怪物信息
                - hero: 英雄信息
                - hand_cards: 手牌列表
                - deck_count: 剩余牌堆数量
                - current_round: 当前回合
                - patterns: 牌型信息字典
            deck_analysis: 完整的牌库分析数据（来自analyze_deck_composition）
                - race_stats: 种族统计
                - point_stats: 点数统计
                - preferred_race: 优先种族
                - pattern_potential: 牌型潜力
                - max_damage_pattern: 最优牌型
        
        Returns:
            dict: 操作指令，格式：
                - {"type": "playCards", "data": {"cards": [索引列表]}} 
                - {"type": "discard", "data": {"cards": [索引列表]}}
        """
        monster = game_state.get('monster')
        hero = game_state.get('hero')
        hand_cards = game_state.get('hand_cards', [])
        patterns = game_state.get('patterns', {})
        hero_power = hero.get('power', 0) if hero else 0
        deck_count = game_state.get('deck_count', 0)
        
        # 提取牌库分析数据
        if deck_analysis:
            deck_race_stats = deck_analysis.get('race_stats', {})
            preferred_race = deck_analysis.get('preferred_race')
            optimal_strategy = deck_analysis.get('optimal_strategy', '同花')
            point_stats = deck_analysis.get('point_stats', {})
            pattern_potential = deck_analysis.get('pattern_potential', {})
        else:
            deck_race_stats = None
            preferred_race = None
            optimal_strategy = '同花'
            point_stats = None
            pattern_potential = None
        
        if not monster or not hero:
            return None
        
        monster_hp = monster.get('hp', 0)
        
        print(f"\n[AI] 🤔 思考中... (目标策略: {optimal_strategy})")
        print(f"[AI] 怪物血量: {monster_hp}/{monster.get('maxHp')}")
        print(f"[AI] 英雄血量: {hero.get('hp')}/{hero.get('maxHp')}")
        print(f"[AI] 手牌数量: {len(hand_cards)}")
        print(f"[AI] 法力值: {hero_power}")
        
        # 1. 先计算当前手牌的最佳伤害
        if hand_cards:
            # 获取装备信息
            equipages = hero.get('equipages', []) if hero else []
            
            best_cards, best_damage, best_pattern_id = self._analyze_best_combo(hand_cards, patterns, equipages)
            
            if best_cards:
                print(f"[AI] 💥 当前最佳伤害: {best_damage} (怪物剩余HP: {monster_hp})")
                
                # 2. 判断能否击杀boss
                if best_damage >= monster_hp:
                    print(f"[AI] ⚡ 致命一击！当前伤害足以击杀boss，直接攻击！")
                    card_indices = [card['index'] for card in best_cards]
                    return {
                        "type": "playCards",
                        "data": {
                            "cards": card_indices
                        }
                    }
                
                # 3. 不能击杀，考虑是否换牌来获得更好的牌型
                if hero_power >= 1 and deck_count > 0:
                    # 先分析手牌潜力（检查是否接近高价值牌型），传入完整牌库分析
                    discard_cards = self._should_discard_cards_smart(
                        hand_cards, monster, hero, patterns, 
                        best_cards, best_damage, best_pattern_id, monster_hp, equipages, hero_power,
                        deck_analysis
                    )
                    if discard_cards:
                        card_indices = [card['index'] for card in discard_cards]
                        print(f"[AI] 🔄 当前伤害不足，决定换牌: {len(discard_cards)}张 {card_indices} (剩余能量:{hero_power})")
                        return {
                            "type": "discard",
                            "data": {
                                "cards": card_indices
                            }
                        }
                    else:
                        # 伤害严重不足但无好的换牌策略，强制换掉最低价值的牌
                        if best_damage < monster_hp * 0.3:  # 伤害不足30%
                            print(f"[AI] ⚠️ 当前伤害严重不足({best_damage}/{monster_hp})，强制换牌")
                            forced_discard = self._force_discard_cards(hand_cards, best_cards)
                            if forced_discard:
                                card_indices = [card['index'] for card in forced_discard]
                                return {
                                    "type": "discard",
                                    "data": {
                                        "cards": card_indices
                                    }
                                }
                
                # 4. 不换牌或无法换牌，直接打出最佳组合
                card_indices = [card['index'] for card in best_cards]
                return {
                    "type": "playCards",
                    "data": {
                        "cards": card_indices
                    }
                }
        
        # 如果没有合适的卡，跳过回合（暂时不实现，总是打牌）
        return None
    
    def _analyze_best_combo(self, hand_cards, patterns, equipages=None):
        """分析当前手牌的最佳组合（考虑装备加成）
        
        Args:
            hand_cards: 手牌列表
            patterns: 牌型信息字典
            equipages: 装备列表
        
        Returns:
            tuple: (最佳卡牌组合, 最佳伤害, 牌型ID)
        """
        if not hand_cards:
            return None, 0, None
        
        best_combo = None
        best_damage = 0
        best_pattern_id = None
        
        # 用于记录分析过程
        all_combos_analyzed = []
        
        for num_cards in range(1, min(6, len(hand_cards) + 1)):
            for combo in combinations(hand_cards, num_cards):
                combo_list = list(combo)
                pattern_id = self.pattern_recognizer.recognize_pattern(combo_list)
                damage = self.pattern_recognizer.calculate_damage(combo_list, pattern_id, patterns, equipages)
                
                # 记录分析结果（只保留前10个最佳）
                all_combos_analyzed.append({
                    'cards': len(combo_list),
                    'pattern_id': pattern_id,
                    'pattern_name': self._get_pattern_name(pattern_id),
                    'damage': damage,
                    'races': [c.get('race') for c in combo_list]
                })
                
                if damage > best_damage:
                    best_damage = damage
                    best_combo = combo_list
                    best_pattern_id = pattern_id
        
        # 打印前5个最佳方案
        top_combos = sorted(all_combos_analyzed, key=lambda x: x['damage'], reverse=True)[:5]
        print(f"[AI] 🔍 分析了{len(all_combos_analyzed)}种组合，前5最佳方案:")
        for i, combo in enumerate(top_combos, 1):
            print(f"  {i}. {combo['cards']}张牌 - {combo['pattern_name']} - 伤害{combo['damage']}")
        
        return best_combo, best_damage, best_pattern_id
    
    def _analyze_hand_potential(self, hand_cards, equipages, monster_hp, current_best_damage,
                                deck_race_stats=None, preferred_race=None):
        """分析手牌潜力，判断是否接近高价值牌型
        
        Args:
            hand_cards: 手牌列表
            equipages: 装备列表
            monster_hp: 怪物血量
            current_best_damage: 当前能打出的最佳伤害
            deck_race_stats: 牌库种族统计 {race: count}
            preferred_race: 优先种族ID（牌库中最多的）
        
        Returns:
            dict: {
                'should_discard': bool,
                'reason': str,
                'discard_cards': list
            }
        """
        from mini_equipage_rules import RACE_WILDCARD, EQUIPAGE_RULES
        
        # 统计种族和点数
        race_counts = {}
        point_counts = {}
        
        for card in hand_cards:
            race = card.get('race')
            point = card['point']
            if race != RACE_WILDCARD:  # 万能牌不计入统计
                race_counts[race] = race_counts.get(race, 0) + 1
                point_counts[point] = point_counts.get(point, 0) + 1
        
        # 检查是否有同花装备加成
        has_flush_equipage = False
        flush_bonus = 0
        if equipages:
            for equip in equipages:
                equip_id = equip.get('id') if isinstance(equip, dict) else equip
                rule = EQUIPAGE_RULES.get(equip_id, {})
                if rule.get('condition_type') == 'pattern':
                    patterns = rule.get('condition_value', [])
                    if PatternRecognizer.PATTERN_FLUSH in patterns:
                        has_flush_equipage = True
                        flush_bonus = rule.get('multiply_bonus', 0)
                        break
        
        # 策略1：如果有同花装备，优先凑同花（激进策略）
        if has_flush_equipage and race_counts:
            max_race = max(race_counts.items(), key=lambda x: x[1])
            max_race_id, max_count = max_race
            
            # 有2张以上同种族就尝试凑同花
            if max_count >= 2:
                other_race_cards = [c for c in hand_cards if c.get('race') != max_race_id and c.get('race') != RACE_WILDCARD]
                if other_race_cards:
                    # 分析能组成的最佳牌型
                    same_race_cards = [c for c in hand_cards if c.get('race') == max_race_id]
                    same_race_points = sorted([c['point'] for c in same_race_cards], reverse=True)
                    need_cards = 5 - max_count
                    
                    # 尝试分析是否能组成同花顺
                    best_pattern_name = "同花"
                    best_multiply = 4
                    best_add = 50
                    estimated_total_points = sum(same_race_points)
                    
                    # 检查同花顺可能性：看现有牌是否连续或接近连续
                    if max_count >= 2:
                        # 检查向下连续：如8、7、6 → 补5、4
                        min_point = min(same_race_points)
                        max_point = max(same_race_points)
                        
                        # 可能性1：向下补充（如8,7,6 → 补5,4）
                        if min_point > need_cards:  # 有足够空间向下补充
                            can_straight_down = True
                            for i in range(need_cards):
                                expected_point = min_point - i - 1
                                if expected_point < 1:
                                    can_straight_down = False
                                    break
                            
                            if can_straight_down:
                                best_pattern_name = "同花顺"
                                best_multiply = 8
                                best_add = 80
                                # 补充的点数
                                for i in range(need_cards):
                                    estimated_total_points += min_point - i - 1
                        
                        # 可能性2：向上补充（如8,7,6 → 补9,10）
                        if not (best_pattern_name == "同花顺") and max_point + need_cards <= 13:
                            can_straight_up = True
                            # 补充向上的点数
                            if can_straight_up:
                                best_pattern_name = "同花顺"
                                best_multiply = 8
                                best_add = 80
                                for i in range(need_cards):
                                    estimated_total_points += max_point + i + 1
                        
                        # 如果不能组成同花顺，估算普通同花
                        if best_pattern_name == "同花":
                            avg_point = sum(same_race_points) / max_count
                            estimated_total_points += avg_point * need_cards
                    
                    # 同花伤害 = (点数总和 + 牌型加成) × (基础倍率 + 装备加成)
                    estimated_damage = (estimated_total_points + best_add) * (best_multiply + flush_bonus)
                    
                    # 决策逻辑：
                    # 1. 如果预期伤害远大于当前最佳伤害（3倍以上），值得尝试
                    # 2. 或者达到击杀阈值
                    should_try = False
                    reason_msg = ""
                    
                    if estimated_damage >= current_best_damage * 3:
                        # 预期伤害是当前的3倍以上，值得赌
                        should_try = True
                        reason_msg = f"预期伤害{int(estimated_damage)} >> 当前{current_best_damage}"
                    else:
                        # 基于击杀阈值判断
                        if max_count >= 4:
                            threshold = monster_hp * 0.6
                            confidence = "高概率"
                        elif max_count == 3:
                            threshold = monster_hp * 0.7
                            confidence = "中等概率"
                        else:  # max_count == 2
                            threshold = monster_hp * 0.9
                            confidence = "赌一把"
                        
                        if estimated_damage >= threshold:
                            should_try = True
                            reason_msg = f"{confidence}，预期{int(estimated_damage)}≥阈值{int(threshold)}"
                    
                    if should_try:
                        discard_count = min(len(other_race_cards), 3)  # 最多换3张
                        return {
                            'should_discard': True,
                            'reason': f'有{max_count}张同种族+同花装备(+{flush_bonus})，换{discard_count}张凑{best_pattern_name}({reason_msg})',
                            'discard_cards': other_race_cards[:discard_count]
                        }
        
        # 策略3：有3张相同点数，换其他凑四条
        if point_counts:
            max_point = max(point_counts.items(), key=lambda x: x[1])
            max_point_val, max_count = max_point
            
            if max_count == 3:
                other_cards = [c for c in hand_cards if c['point'] != max_point_val]
                if other_cards:
                    # 四条伤害：(点数×5 + 70加成) × 7倍率
                    estimated_damage = (max_point_val * 5 + 70) * 7
                    if estimated_damage >= monster_hp * 0.7:
                        return {
                            'should_discard': True,
                            'reason': f'有3张{max_point_val}点，换牌冲击四条(预期伤害{estimated_damage})',
                            'discard_cards': other_cards[:2]
                        }
        
        return {
            'should_discard': False,
            'reason': None,
            'discard_cards': None
        }
    
    def _should_discard_cards_smart(self, hand_cards, monster, hero, patterns, 
                                     best_combo, best_damage, best_pattern_id, monster_hp, equipages=None, hero_power=0,
                                     deck_analysis=None):
        """智能换牌决策（基于牌库分析的最优伤害策略）
        
        核心策略：根据牌库分析结果，朝着最高伤害潜力的牌型努力
        1. 使用牌库分析的optimal_strategy作为目标牌型
        2. 分析当前手牌与目标牌型的差距
        3. 根据点数统计和种族统计，判断换牌成功概率
        4. 只在换牌有合理成功率时才换，避免浪费能量
        5. 根据剩余能量决定换牌数量（能量充足时多换）
        
        Args:
            hand_cards: 所有手牌
            monster: 怪物信息
            hero: 英雄信息
            patterns: 牌型数据
            best_combo: 当前最佳组合
            best_damage: 当前最佳伤害
            best_pattern_id: 当前牌型ID
            monster_hp: 怪物血量
            equipages: 装备列表
            hero_power: 当前剩余能量
            deck_analysis: 完整的牌库分析数据
                - optimal_strategy: 最优牌型策略
                - pattern_potential: 各牌型潜力评分
                - race_stats: 种族统计
                - point_stats: 点数统计
        
        Returns:
            list: 要换掉的牌，或None表示不换牌
        """
        # 提取牌库分析数据
        if deck_analysis:
            optimal_strategy = deck_analysis.get('optimal_strategy', '同花')
            pattern_potential = deck_analysis.get('pattern_potential', {})
            deck_race_stats = deck_analysis.get('race_stats', {})
            preferred_race = deck_analysis.get('preferred_race')
            point_stats = deck_analysis.get('point_stats', {})
        else:
            # 无牌库分析时的默认策略
            optimal_strategy = '同花'
            pattern_potential = {}
            deck_race_stats = None
            preferred_race = None
            point_stats = None
        
        if not hand_cards or len(hand_cards) < 3:
            return None
        
        # 分析手牌潜力（传入牌库统计）
        potential_analysis = self._analyze_hand_potential(hand_cards, equipages, monster_hp, best_damage,
                                                         deck_race_stats, preferred_race)
        
        if potential_analysis['should_discard']:
            print(f"[AI] 💡 潜力分析: {potential_analysis['reason']}")
            # 根据能量限制换牌数量
            discard_cards = potential_analysis['discard_cards']
            max_discard = min(len(discard_cards), max(1, hero_power))  # 至少换1张，最多换能量值数量
            return discard_cards[:max_discard]
        
        # 原有的目标导向策略
        target_pattern = self._calculate_target_pattern(monster_hp, hand_cards, patterns)
        print(f"[AI] 🎯 目标分析: 需要达到 {self._get_pattern_name(target_pattern)} 级别 (需{monster_hp}伤害, 当前{best_damage})")
        
        # 2. 如果当前牌型已经达到或超过目标，不换牌（理论上不应该走到这里）
        if self._is_pattern_better_or_equal(best_pattern_id, target_pattern):
            return None
        
        # 3. 分析手牌潜力：看能否通过换牌凑成目标牌型（传入完整牌库分析）
        discard_strategy = self._analyze_discard_strategy(
            hand_cards, best_combo, target_pattern, best_pattern_id, hero_power,
            deck_analysis, optimal_strategy
        )
        
        if discard_strategy:
            return discard_strategy
        
        return None
    
    def _calculate_target_pattern(self, monster_hp, hand_cards, patterns):
        """根据boss血量计算需要的目标牌型
        
        Args:
            monster_hp: 怪物血量
            hand_cards: 手牌列表
            patterns: 牌型信息字典
        
        Returns:
            int: 目标牌型ID
        """
        # 估算不同牌型的平均伤害（基于手牌平均点数）
        avg_point = sum(c['point'] for c in hand_cards) / len(hand_cards) if hand_cards else 5
        hand_size = len(hand_cards)
        
        # 根据怪物血量推荐牌型
        if monster_hp >= 2000:
            # 超高血量：需要顶级牌型
            return PatternRecognizer.PATTERN_FOUR  # 至少四条
        elif monster_hp >= 1000:
            # 高血量：需要好牌型
            return PatternRecognizer.PATTERN_FULL_HOUSE  # 至少葫芦
        elif monster_hp >= 500:
            # 中等血量：需要中等牌型
            return PatternRecognizer.PATTERN_FLUSH  # 至少同花
        elif monster_hp >= 200:
            # 较低血量：三连或两对
            return PatternRecognizer.PATTERN_THREE
        else:
            # 很低血量：对子即可
            return PatternRecognizer.PATTERN_PAIR
    
    def _is_pattern_better_or_equal(self, current_pattern, target_pattern):
        """判断当前牌型是否优于或等于目标牌型
        
        Args:
            current_pattern: 当前牌型ID
            target_pattern: 目标牌型ID
        
        Returns:
            bool: True表示当前牌型足够好
        """
        # 牌型优先级（数字越小越好）
        pattern_rank = {
            PatternRecognizer.PATTERN_FLUSH_FIVE: 1,
            PatternRecognizer.PATTERN_FLUSH_FULL: 2,
            PatternRecognizer.PATTERN_FIVE: 3,
            PatternRecognizer.PATTERN_STRAIGHT_FLUSH: 4,
            PatternRecognizer.PATTERN_FOUR: 5,
            PatternRecognizer.PATTERN_FULL_HOUSE: 6,
            PatternRecognizer.PATTERN_FLUSH: 7,
            PatternRecognizer.PATTERN_STRAIGHT: 8,
            PatternRecognizer.PATTERN_THREE: 9,
            PatternRecognizer.PATTERN_TWO_PAIR: 10,
            PatternRecognizer.PATTERN_PAIR: 11,
            PatternRecognizer.PATTERN_HIGH: 12,
        }
        
        current_rank = pattern_rank.get(current_pattern, 99)
        target_rank = pattern_rank.get(target_pattern, 99)
        
        return current_rank <= target_rank
    
    def _analyze_discard_strategy(self, hand_cards, best_combo, target_pattern, current_pattern, hero_power=0,
                                   deck_analysis=None, optimal_strategy='同花'):
        """分析换牌策略：根据最优策略决定换哪些牌（基于牌库分析）
        
        核心改进：基于牌库分析结果，朝着最高期望伤害的牌型努力
        - 使用optimal_strategy作为主要目标
        - 根据点数/种族统计判断换牌成功率
        - 只在有合理成功率时才换牌
        - 根据剩余能量决定换牌数量
        
        Args:
            hand_cards: 所有手牌
            best_combo: 当前最佳组合
            target_pattern: 目标牌型ID（向下兼容）
            current_pattern: 当前牌型ID
            hero_power: 当前剩余能量
            deck_analysis: 完整牌库分析数据
            optimal_strategy: 最优策略名称（同花/顺子/四条等）
        
        Returns:
            list: 要换掉的牌，或None表示不换牌
        """
        # 提取牌库分析数据
        if deck_analysis:
            pattern_potential = deck_analysis.get('pattern_potential', {})
            deck_race_stats = deck_analysis.get('race_stats', {})
            preferred_race = deck_analysis.get('preferred_race')
            point_stats = deck_analysis.get('point_stats', {})
        else:
            pattern_potential = {}
            deck_race_stats = None
            preferred_race = None
            point_stats = None
        
        from mini_equipage_rules import RACE_WILDCARD
        
        # 根据能量决定最大换牌数
        if hero_power >= 3:
            max_discard_limit = 3  # 能量充足，激进换牌
        elif hero_power == 2:
            max_discard_limit = 2  # 中等能量
        else:
            max_discard_limit = 1  # 能量不足，保守换牌
        
        print(f"[AI] 💰 能量分析: 剩余{hero_power}点，本次最多换{max_discard_limit}张")
        
        # 找出未使用的牌
        best_combo_indices = {card['index'] for card in best_combo}
        unused_cards = [card for card in hand_cards if card['index'] not in best_combo_indices]
        
        # 万能牌(race=6)永远不换
        wildcards = [c for c in hand_cards if c.get('race') == RACE_WILDCARD]
        
        if not unused_cards:
            # 所有牌都在用，换掉最低点数的牌（但保护万能牌）
            sorted_cards = sorted(hand_cards, key=lambda c: (c.get('race') == RACE_WILDCARD, c['point']))
            return sorted_cards[:min(max_discard_limit, len(sorted_cards))]
        
        # ===== 新增：分析手牌和牌库结构 =====
        point_counts_hand = {}  # 手牌中的点数分布
        race_counts_hand = {}   # 手牌中的种族分布
        points_list = []
        
        for card in hand_cards:
            point = card['point']
            race = card.get('race')
            if race != RACE_WILDCARD:
                point_counts_hand[point] = point_counts_hand.get(point, 0) + 1
                race_counts_hand[race] = race_counts_hand.get(race, 0) + 1
                points_list.append(point)
        
        # 打印手牌分析
        print(f"[AI] 🎴 手牌分析:")
        print(f"     点数分布: {dict(sorted(point_counts_hand.items(), key=lambda x: -x[1])[:5])}")  # 前5个
        print(f"     种族分布: {dict(sorted(race_counts_hand.items(), key=lambda x: -x[1]))}")
        
        # ===== 根据目标牌型决定策略（加入可行性检查）=====
        if target_pattern in [PatternRecognizer.PATTERN_FOUR, PatternRecognizer.PATTERN_FIVE]:
            # 目标：凑四条/五条 - 保留最多重复的点数
            if point_counts_hand:
                max_count = max(point_counts_hand.values())
                if max_count >= 2:
                    keep_point = [p for p, cnt in point_counts_hand.items() if cnt == max_count][0]
                    
                    # 检查：手里有几张这个点数，还需要几张才能凑成四条
                    need_count = 4 - max_count
                    print(f"[AI] 🎯 四条策略分析: 手里有{max_count}张{keep_point}点，还需{need_count}张")
                    
                    # 如果只差1-2张，有希望凑成，采用策略
                    if need_count <= 2:
                        discard = [c for c in unused_cards 
                                  if c['point'] != keep_point and c.get('race') != RACE_WILDCARD]
                        if discard:
                            final_discard = discard[:min(max_discard_limit, len(discard))]
                            print(f"[AI] 💡 四条策略: 保留{max_count}张{keep_point}点，换{len(final_discard)}张")
                            return final_discard
                    else:
                        print(f"[AI] ⚠️ 四条策略不可行: 差距过大({need_count}张)，放弃")
        
        elif target_pattern == PatternRecognizer.PATTERN_FULL_HOUSE:
            # 目标：凑葫芦(3+2) - 保留有2张以上的点数
            multi_points = [p for p, cnt in point_counts_hand.items() if cnt >= 2]
            if len(multi_points) >= 1:  # 至少有一组对子
                print(f"[AI] 🎯 葫芦策略分析: 有{len(multi_points)}组对子 {multi_points}")
                discard = [c for c in unused_cards 
                          if c['point'] not in multi_points and c.get('race') != RACE_WILDCARD]
                if discard:
                    final_discard = discard[:min(max_discard_limit, len(discard))]
                    print(f"[AI] 💡 葫芦策略: 保留对子组，换{len(final_discard)}张")
                    return final_discard
            else:
                print(f"[AI] ⚠️ 葫芦策略不可行: 没有对子")
        
        elif target_pattern in [PatternRecognizer.PATTERN_STRAIGHT, PatternRecognizer.PATTERN_STRAIGHT_FLUSH]:
            # 目标：凑顺子 - 保留连续或接近连续的点数
            if points_list:
                points_list.sort()
                best_seq_cards = self._find_best_sequence_cards(hand_cards, unused_cards)
                if best_seq_cards and len(best_seq_cards) >= 3:
                    keep_indices = {c['index'] for c in best_seq_cards}
                    discard = [c for c in unused_cards 
                              if c['index'] not in keep_indices and c.get('race') != RACE_WILDCARD]
                    if discard:
                        seq_points = [c['point'] for c in best_seq_cards]
                        print(f"[AI] 🎯 顺子策略分析: 已有{len(best_seq_cards)}张连续 {seq_points}")
                        final_discard = discard[:min(max_discard_limit, len(discard))]
                        print(f"[AI] 💡 顺子策略: 保留连续序列，换{len(final_discard)}张")
                        return final_discard
                else:
                    print(f"[AI] ⚠️ 顺子策略不可行: 连续牌太少(<3张)")
        
        elif target_pattern in [PatternRecognizer.PATTERN_FLUSH, PatternRecognizer.PATTERN_STRAIGHT_FLUSH]:
            # 目标：凑同花 - 优先保留牌库中数量多的种族，其次是手牌中最多的种族
            if race_counts_hand:
                # 如果有优先种族推荐，且手里有该种族的牌，优先采用
                keep_race = None
                max_race_count = 0
                
                if preferred_race and preferred_race in race_counts_hand:
                    keep_race = preferred_race
                    max_race_count = race_counts_hand[preferred_race]
                    race_names = {1: "野兽", 2: "鱼人", 3: "龙", 4: "机械", 6: "万能"}
                    race_name = race_names.get(preferred_race, f"种族{preferred_race}")
                    print(f"[AI] 🎴 采用牌库推荐种族: {race_name} (牌库中最多)")
                else:
                    # 否则选择手牌中最多的种族
                    max_race_count = max(race_counts_hand.values())
                    keep_race = [r for r, cnt in race_counts_hand.items() if cnt == max_race_count][0]
                
                if max_race_count >= 3:
                    need_count = 5 - max_race_count
                    
                    race_names = {1: "野兽", 2: "鱼人", 3: "龙", 4: "机械", 6: "万能"}
                    race_name = race_names.get(keep_race, f"种族{keep_race}")
                    print(f"[AI] 🎯 同花策略分析: 手里有{max_race_count}张{race_name}，还需{need_count}张")
                    
                    # 如果只差1-2张，有希望凑成
                    if need_count <= 2:
                        discard = [c for c in unused_cards 
                                  if c.get('race') != keep_race and c.get('race') != RACE_WILDCARD]
                        if discard:
                            final_discard = discard[:min(max_discard_limit, len(discard))]
                            print(f"[AI] 💡 同花策略: 保留{max_race_count}张{race_name}，换{len(final_discard)}张")
                            return final_discard
                    else:
                        print(f"[AI] ⚠️ 同花策略不可行: 差距过大({need_count}张)")
                else:
                    print(f"[AI] ⚠️ 同花策略不可行: 同种族牌太少(<3张)")
        
        elif target_pattern == PatternRecognizer.PATTERN_THREE:
            # 目标：凑三连 - 保留已有对子
            pairs = [p for p, cnt in point_counts_hand.items() if cnt >= 2]
            if pairs:
                need_count = 3 - max([point_counts_hand[p] for p in pairs])
                print(f"[AI] 🎯 三连策略分析: 有对子{pairs}，还需{need_count}张")
                
                if need_count <= 1:  # 只差1张，可以尝试
                    discard = [c for c in unused_cards 
                              if c['point'] not in pairs and c.get('race') != RACE_WILDCARD]
                    if discard:
                        final_discard = discard[:min(max_discard_limit, len(discard))]
                        print(f"[AI] 💡 三连策略: 保留对子，换{len(final_discard)}张")
                        return final_discard
                else:
                    print(f"[AI] ⚠️ 三连策略不够理想: 还需{need_count}张")
        
        # 通用策略：换掉点数最低的未使用牌（但保护万能牌和高点数牌）
        unused_sorted = sorted(unused_cards, 
                              key=lambda c: (c.get('race') == RACE_WILDCARD, -c['point'] if c['point'] >= 11 else c['point']))
        final_discard = unused_sorted[:min(max_discard_limit, len(unused_sorted))]
        
        print(f"[AI] 💡 通用策略: 换掉{len(final_discard)}张最低点数的牌")
        return final_discard
    
    def _get_race_name(self, race_id):
        """获取种族名称"""
        race_names = {1: "野兽", 2: "鱼人", 3: "龙", 4: "机械", 5: "中立", 6: "万能"}
        return race_names.get(race_id, f"种族{race_id}")
    
    def _find_best_sequence_cards(self, hand_cards, unused_cards):
        """查找手牌中最有顺子潜力的牌组
        
        Args:
            hand_cards: 所有手牌
            unused_cards: 未使用的牌
        
        Returns:
            list: 最佳顺子序列的牌
        """
        from mini_equipage_rules import RACE_WILDCARD
        
        # 获取所有非万能牌的点数（万能牌可以填补空缺）
        points = sorted(set(c['point'] for c in hand_cards if c.get('race') != RACE_WILDCARD))
        
        if len(points) < 3:
            return None
        
        # 查找最长的连续或接近连续序列（允许1个空缺）
        best_seq = []
        current_seq = [points[0]]
        
        for i in range(1, len(points)):
            gap = points[i] - points[i-1]
            if gap == 1:  # 连续
                current_seq.append(points[i])
            elif gap == 2 and len(current_seq) >= 2:  # 1个空缺，且已有2张
                current_seq.append(points[i])
            else:  # 断开
                if len(current_seq) > len(best_seq):
                    best_seq = current_seq[:]
                current_seq = [points[i]]
        
        if len(current_seq) > len(best_seq):
            best_seq = current_seq
        
        # 返回这些点数对应的牌
        if len(best_seq) >= 3:
            return [c for c in hand_cards if c['point'] in best_seq]
        
        return None
    
    def _force_discard_cards(self, hand_cards, best_combo):
        """强制换牌：当伤害严重不足时
        
        Args:
            hand_cards: 所有手牌
            best_combo: 当前最佳组合
        
        Returns:
            list: 要换掉的牌
        """
        best_combo_indices = {card['index'] for card in best_combo}
        unused_cards = [card for card in hand_cards if card['index'] not in best_combo_indices]
        
        if unused_cards:
            # 换掉未使用的低点数牌
            unused_sorted = sorted(unused_cards, key=lambda c: c['point'])
            return unused_sorted[:min(3, len(unused_sorted))]
        else:
            # 全部在用，换掉整个手牌中点数最低的
            sorted_all = sorted(hand_cards, key=lambda c: c['point'])
            return sorted_all[:min(2, len(sorted_all))]

        """判断是否需要换牌（智能策略）
        
        智能策略：
        1. 分析每张牌的价值（点数、潜在组合、种族）
        2. 识别"听牌"状态（差1-2张就能凑成好牌型）
        3. 保留有潜力的牌，换掉孤立的低价值牌
        4. 根据当前牌型决定换牌激进程度
        
        Args:
            hand_cards: 手牌列表
            monster: 怪物信息
            hero: 英雄信息
            patterns: 牌型信息字典
            best_combo: 当前最佳卡牌组合
            best_pattern_id: 当前最佳牌型ID
        
        Returns:
            list: 需要换掉的卡牌列表，如果不需要换牌返回None
        """
        if not hand_cards or len(hand_cards) < 3:
            return None  # 手牌太少，不换
        
        if not best_combo or not best_pattern_id:
            return None
        
        # 如果当前牌型很好（四条及以上），不换牌
        good_patterns = [
            PatternRecognizer.PATTERN_FLUSH_FIVE,
            PatternRecognizer.PATTERN_FLUSH_FULL,
            PatternRecognizer.PATTERN_FIVE,
            PatternRecognizer.PATTERN_STRAIGHT_FLUSH,
            PatternRecognizer.PATTERN_FOUR,
            PatternRecognizer.PATTERN_FULL_HOUSE,
        ]
        
        if best_pattern_id in good_patterns:
            print(f"[AI] 💎 当前牌型已经很好 ({self._get_pattern_name(best_pattern_id)})，不换牌")
            return None
        
        # 找出没有参与最佳组合的牌
        best_combo_indices = {card['index'] for card in best_combo} if best_combo else set()
        unused_cards = [card for card in hand_cards if card['index'] not in best_combo_indices]
        
        # 如果没有未使用的牌，说明所有牌都有用，不换
        if not unused_cards:
            return None
        
        # 分析每张未使用牌的价值
        card_values = []
        for card in unused_cards:
            value = self._calculate_card_value(card, hand_cards, best_combo)
            card_values.append({
                'card': card,
                'value': value,
                'point': card['point'],
                'race': card['race']
            })
        
        # 按价值排序（价值低的优先换掉）
        card_values.sort(key=lambda x: x['value'])
        
        # 根据当前牌型决定换牌数量
        if best_pattern_id == PatternRecognizer.PATTERN_HIGH:
            # 高牌：激进换牌，换2-3张最低价值的牌
            max_discard = min(3, len(card_values))
            threshold = 15  # 价值阈值
        elif best_pattern_id == PatternRecognizer.PATTERN_PAIR:
            # 对子：中等激进，换1-2张
            max_discard = min(2, len(card_values))
            threshold = 10
        elif best_pattern_id in [PatternRecognizer.PATTERN_TWO_PAIR, PatternRecognizer.PATTERN_THREE]:
            # 两对/三连：保守换牌，只换1张最差的
            max_discard = min(1, len(card_values))
            threshold = 8
        else:
            # 其他情况（同花、顺子等）：牌型已经不错，不换
            return None
        
        # 选择要换掉的牌（价值低于阈值的牌）
        cards_to_discard = []
        for cv in card_values[:max_discard]:
            if cv['value'] < threshold:
                cards_to_discard.append(cv['card'])
        
        if cards_to_discard:
            points = [c['point'] for c in cards_to_discard]
            indices = [c['index'] for c in cards_to_discard]
            values = [cv['value'] for cv in card_values[:len(cards_to_discard)]]
            print(f"[AI] 🔄 智能换牌分析:")
            print(f"     当前牌型: {self._get_pattern_name(best_pattern_id)}")
            print(f"     换掉: {len(cards_to_discard)}张 索引{indices} 点数{points} 价值{values}")
            return cards_to_discard
        
        print(f"[AI] 💭 未使用的牌价值都不低，保留不换")
        return None
    
    def _calculate_card_value(self, card, all_cards, best_combo):
        """计算单张牌的价值
        
        综合考虑：
        1. 点数大小（基础价值）
        2. 是否能与其他牌组合（潜力价值）
        3. 种族相同的牌数量（同花潜力）
        4. 点数接近的牌数量（顺子潜力）
        
        Args:
            card: 要评估的卡牌
            all_cards: 所有手牌
            best_combo: 当前最佳组合
        
        Returns:
            int: 卡牌价值分数（0-100），分数越高越有价值
        """
        value = 0
        
        # 1. 基础点数价值（0-13分）
        value += card['point']
        
        # 2. 组合潜力：统计相同点数的牌数量
        same_point_count = sum(1 for c in all_cards if c['point'] == card['point'])
        if same_point_count >= 4:
            value += 40  # 已经有4张，非常有价值（可能凑五条/四条）
        elif same_point_count == 3:
            value += 25  # 有3张，很有价值（可能凑四条/葫芦）
        elif same_point_count == 2:
            value += 15  # 有2张，有价值（可能凑三条/葫芦）
        
        # 3. 同花潜力：统计相同种族的牌数量
        same_race_count = sum(1 for c in all_cards if c['race'] == card['race'])
        if same_race_count >= 4:
            value += 20  # 已经有4张同种族，可能凑同花
        elif same_race_count == 3:
            value += 10  # 有3张同种族
        
        # 4. 顺子潜力：检查是否有点数接近的牌
        nearby_cards = sum(1 for c in all_cards 
                          if c['point'] != card['point'] and abs(c['point'] - card['point']) <= 2)
        if nearby_cards >= 3:
            value += 15  # 有多张点数接近的牌，可能凑顺子
        elif nearby_cards >= 2:
            value += 8
        
        # 5. 如果已经在最佳组合中，大幅提升价值（避免换掉）
        if any(c['index'] == card['index'] for c in best_combo):
            value += 50
        
        return value
    
    def _select_best_cards(self, hand_cards, monster, hero, patterns):
        """选择最佳卡牌组合（废弃，改用_analyze_best_combo）
        
        为了保持兼容性保留此方法，实际调用_analyze_best_combo
        """
        equipages = hero.get('equipages', []) if hero else []
        best_combo, best_damage, best_pattern_id = self._analyze_best_combo(hand_cards, patterns, equipages)
        
        if best_combo:
            # 显示选择的牌型
            pattern_name = self._get_pattern_name(best_pattern_id)
            card_indices = [c['index'] for c in best_combo]
            total_points = sum(c['point'] for c in best_combo)
            
            print(f"[AI] ✨ 选择最佳牌型: {pattern_name}")
            print(f"[AI] 🎴 出牌: {len(best_combo)}张 {card_indices}")
            print(f"[AI] 📊 点数总和: {total_points}")
            print(f"[AI] 💥 预计伤害: {best_damage}")
            
            return best_combo
        
        return None
    
    def _get_pattern_name(self, pattern_id):
        """获取牌型名称
        
        Args:
            pattern_id: 牌型ID
        
        Returns:
            str: 牌型名称
        """
        pattern_names = {
            40001: "同花五条",
            40002: "同花葫芦",
            40003: "五条",
            40004: "同花顺",
            40005: "四条",
            40006: "葫芦",
            40007: "同花",
            40008: "顺子",
            40009: "三连",
            40010: "两对",
            40011: "对子",
            40012: "高牌"
        }
        return pattern_names.get(pattern_id, f"未知牌型({pattern_id})")
    
    def should_continue_game(self, game_state):
        """判断是否应该继续游戏
        
        Args:
            game_state: 游戏状态
        
        Returns:
            bool: True表示继续，False表示结束
        """
        hero = game_state.get('hero')
        monster = game_state.get('monster')
        
        if not hero or not monster:
            return False
        
        # 英雄死亡
        if hero.get('hp', 0) <= 0:
            print("[AI] ☠️ 英雄已死亡，游戏结束")
            return False
        
        # 怪物死亡
        if monster.get('hp', 0) <= 0:
            print("[AI] 🎉 怪物已击败！")
            return True
        
        # 没有手牌且牌堆为空
        if not game_state.get('hand_cards') and game_state.get('deck_count', 0) == 0:
            print("[AI] 📭 没有卡牌了")
            return False
        
        return True


def format_game_state(game_state):
    """格式化游戏状态用于显示
    
    Args:
        game_state: 游戏状态字典
    
    Returns:
        str: 格式化的状态字符串
    """
    lines = []
    lines.append("="*60)
    lines.append("📊 当前游戏状态")
    lines.append("="*60)
    
    # 怪物信息
    monster = game_state.get('monster')
    if monster:
        lines.append(f"👾 怪物: HP={monster.get('hp')}/{monster.get('maxHp')} ATK={monster.get('attack')}")
    
    # 英雄信息
    hero = game_state.get('hero')
    if hero:
        lines.append(f"🦸 英雄: HP={hero.get('hp')}/{hero.get('maxHp')} ATK={hero.get('attack')}")
    
    # 手牌信息
    hand_cards = game_state.get('hand_cards', [])
    lines.append(f"🎴 手牌: {len(hand_cards)} 张")
    for card in hand_cards:
        lines.append(f"  [{card['index']}] 种族={card['race']} 点数={card['point']}")
    
    # 牌堆信息
    deck_count = game_state.get('deck_count', 0)
    lines.append(f"📚 剩余牌堆: {deck_count} 张")
    
    lines.append("="*60)
    return "\n".join(lines)


def evaluate_equipage_value(equip_id, deck_race_stats, preferred_race, current_equipages=None):
    """评估装备价值（基于牌库组成）
    
    Args:
        equip_id: 装备ID
        deck_race_stats: 牌库种族统计 {race: count}
        preferred_race: 优先种族ID（牌库中最多的）
        current_equipages: 当前已有装备列表
    
    Returns:
        int: 装备价值评分 (0-100)
    """
    from mini_equipage_rules import EQUIPAGE_RULES, PATTERN_FLUSH, PATTERN_STRAIGHT_FLUSH, RACE_BEAST, RACE_MURLOC, RACE_DRAGON, RACE_MECH
    
    rule = EQUIPAGE_RULES.get(equip_id)
    if not rule:
        return 0  # 未知装备
    
    condition_type = rule.get('condition_type')
    condition_value = rule.get('condition_value')
    multiply_bonus = rule.get('multiply_bonus', 0)
    
    base_score = multiply_bonus  # 基础分=倍率加成
    
    # 根据条件类型和牌库组成计算额外加分
    bonus_score = 0
    
    if condition_type == 'pattern':
        # 牌型条件装备
        patterns = condition_value if isinstance(condition_value, list) else [condition_value]
        
        if PATTERN_FLUSH in patterns or PATTERN_STRAIGHT_FLUSH in patterns:
            # 同花相关装备
            if preferred_race and deck_race_stats:
                preferred_count = deck_race_stats.get(preferred_race, 0)
                total_cards = sum(deck_race_stats.values())
                
                if total_cards > 0:
                    race_ratio = preferred_count / total_cards
                    # 如果牌库中该种族占比>40%，大幅加分
                    if race_ratio > 0.4:
                        bonus_score += 40
                    elif race_ratio > 0.3:
                        bonus_score += 20
                    elif race_ratio > 0.25:
                        bonus_score += 10
    
    elif condition_type == 'race':
        # 种族条件装备
        target_race = condition_value
        if target_race == preferred_race:
            # 装备要求的种族正好是牌库最多的种族
            bonus_score += 50
        elif deck_race_stats and target_race in deck_race_stats:
            race_count = deck_race_stats.get(target_race, 0)
            total_cards = sum(deck_race_stats.values())
            if total_cards > 0:
                race_ratio = race_count / total_cards
                # 按照该种族在牌库中的占比加分
                bonus_score += int(race_ratio * 100)
    
    elif condition_type == 'race_count':
        # 种族数量条件（如"打出3张以上龙牌"）
        target_race = condition_value[0] if isinstance(condition_value, list) else condition_value
        if target_race == preferred_race:
            bonus_score += 40
        elif deck_race_stats and target_race in deck_race_stats:
            race_count = deck_race_stats.get(target_race, 0)
            # 如果牌库中该种族数量>=10，说明容易凑齐
            if race_count >= 10:
                bonus_score += 30
            elif race_count >= 5:
                bonus_score += 15
    
    total_score = base_score + bonus_score
    return min(total_score, 100)  # 最高100分


def rank_equipages_by_value(shop_equipages, deck_race_stats, preferred_race, current_equipages=None):
    """根据价值对商店装备排序
    
    Args:
        shop_equipages: 商店装备列表 [{id, price, status}, ...]
        deck_race_stats: 牌库种族统计
        preferred_race: 优先种族
        current_equipages: 当前已有装备
    
    Returns:
        list: 排序后的装备列表，按价值从高到低
    """
    from mini_game_data import get_game_data
    game_data = get_game_data()
    
    equipage_values = []
    
    for item in shop_equipages:
        equip_id = item.get('id')
        price = item.get('price')
        status = item.get('status')
        
        if status != 0:  # 非可购买状态
            continue
        
        value = evaluate_equipage_value(equip_id, deck_race_stats, preferred_race, current_equipages)
        value_per_coin = value / price if price > 0 else 0  # 性价比
        
        equipage_values.append({
            'item': item,
            'equip_id': equip_id,
            'equip_name': game_data.get_equipage_name(equip_id),
            'price': price,
            'value': value,
            'value_per_coin': value_per_coin
        })
    
    # 按性价比排序（价值/价格）
    equipage_values.sort(key=lambda x: x['value_per_coin'], reverse=True)
    
    return equipage_values


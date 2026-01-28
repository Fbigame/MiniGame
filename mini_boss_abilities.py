# -*- coding: utf-8 -*-
"""
Boss技能效果配置
解析并规范化所有Boss技能的效果
"""

# 种族常量
RACE_BEAST = 1    # 野兽
RACE_MURLOC = 2   # 鱼人
RACE_DRAGON = 3   # 龙
RACE_MECH = 4     # 机械
RACE_NEUTRAL = 5  # 中立
RACE_WILDCARD = 6 # 全能（融合怪，可当任何种族）

# Boss技能配置
BOSS_ABILITIES = {
    # ========== 伤害屏蔽类（特定种族不计伤害）==========
    60001: {  # 愿者上钩
        'name': '愿者上钩',
        'type': 'damage_block_race',
        'blocked_race': RACE_MURLOC,
        'desc': '所有鱼人牌造成的伤害不计入伤害统计'
    },
    60002: {  # 强化阻止
        'name': '强化阻止',
        'type': 'damage_block_race',
        'blocked_race': RACE_MECH,
        'desc': '所有机械牌造成的伤害不计入伤害统计'
    },
    60003: {  # 野兽之王
        'name': '野兽之王',
        'type': 'damage_block_race',
        'blocked_race': RACE_BEAST,
        'desc': '所有野兽牌造成的伤害不计入伤害统计'
    },
    60004: {  # 洞察未来
        'name': '洞察未来',
        'type': 'damage_block_race',
        'blocked_race': RACE_DRAGON,
        'desc': '所有龙牌造成的伤害不计入伤害统计'
    },
    
    # ========== 攻击力过滤类 ==========
    60010: {  # 万物尽焚！
        'name': '万物尽焚！',
        'type': 'damage_block_point',
        'condition': 'gt',  # greater than
        'point_threshold': 10,
        'desc': '所有攻击力大于10的牌造成的伤害不计入伤害统计'
    },
    60015: {  # 偶数之王
        'name': '偶数之王',
        'type': 'damage_block_parity',
        'parity': 'even',
        'desc': '所有偶数攻击力牌造成的伤害不计入伤害统计'
    },
    60016: {  # 奇数之王
        'name': '奇数之王',
        'type': 'damage_block_parity',
        'parity': 'odd',
        'desc': '所有奇数攻击力牌造成的伤害不计入伤害统计'
    },
    
    # ========== 手牌/法力限制类 ==========
    60005: {  # 归我了
        'name': '归我了',
        'type': 'hand_limit',
        'hand_limit_change': -2,
        'desc': '手牌上限-2'
    },
    60008: {  # 摧毁灵魂
        'name': '摧毁灵魂',
        'type': 'mana_destroy',
        'desc': '摧毁你的法力水晶'
    },
    
    # ========== 出牌限制类 ==========
    60006: {  # 挂机成瘾
        'name': '挂机成瘾',
        'type': 'turn_limit',
        'blocked_turns': 2,
        'desc': '前2次出牌造成的伤害不计入伤害统计'
    },
    60007: {  # 高效谈判
        'name': '高效谈判',
        'type': 'card_count_required',
        'required_count': 5,
        'desc': '每次必须出5张牌'
    },
    60013: {  # 娜迦远征
        'name': '娜迦远征',
        'type': 'early_turn_card_limit',
        'limited_turns': 2,
        'required_count': 3,
        'desc': '前2次出牌必须出3张牌'
    },
    
    # ========== 伤害计算修改类 ==========
    60011: {  # 缝合完毕
        'name': '缝合完毕',
        'type': 'damage_multiplier',
        'multiplier': 0.5,
        'desc': '只会受到一半的伤害值'
    },
    60017: {  # 圣光恩泽
        'name': '圣光恩泽',
        'type': 'pattern_bonus_block',
        'desc': '所有牌型加分不计入伤害统计'
    },
    
    # ========== 资源影响类 ==========
    60012: {  # 理财之道
        'name': '理财之道',
        'type': 'coin_cost_per_card',
        'cost': 1,
        'desc': '每打出一张牌，就失去1金币，可负债'
    },
    60019: {  # 好运当投
        'name': '好运当投',
        'type': 'equipage_destroy_reward',
        'destroy_count': 2,
        'coin_multiplier': 2,
        'desc': '摧毁你的2个饰品，赢得对战后获得的金币翻倍'
    },
    60020: {  # 法力风暴
        'name': '法力风暴',
        'type': 'shop_cost_increase',
        'refresh_cost_increase': 1,
        'equipage_price': 4,
        'desc': '下次商店刷新消耗+1金币，饰品售价改为4金币'
    },
    
    # ========== 特殊效果类 ==========
    60009: {  # 香蕉明猩
        'name': '香蕉明猩',
        'type': 'after_play_add_cards',
        'add_count': 2,
        'add_cards': [30003, 30016, 30029, 30042],  # 攻击力为1的牌
        'desc': '每次出牌后，将2张攻击力为1的牌加入手牌'
    },
    60014: {  # 随风而行
        'name': '随风而行',
        'type': 'pattern_history_block',
        'desc': '打出已打出过的牌型时，该牌型造成的伤害不计入伤害统计'
    },
    60018: {  # 吞噬
        'name': '吞噬',
        'type': 'deck_destroy_per_play',
        'destroy_count': 3,
        'desc': '每次出牌后弃掉牌库中的3张牌'
    },
}


def get_ability_config(ability_id):
    """获取技能配置"""
    if isinstance(ability_id, dict):
        ability_id = ability_id.get('id')
    return BOSS_ABILITIES.get(ability_id)


def apply_ability_to_damage(ability_id, cards, damage, pattern_add, game_state=None):
    """
    应用Boss技能对伤害的影响
    
    Args:
        ability_id: 技能ID
        cards: 打出的卡牌列表
        damage: 原始伤害值
        pattern_add: 牌型加成值
        game_state: 游戏状态（用于检查回合数等）
    
    Returns:
        int: 修正后的伤害值
    """
    config = get_ability_config(ability_id)
    if not config:
        return damage
    
    ability_type = config.get('type')
    
    # 1. 伤害屏蔽 - 特定种族
    if ability_type == 'damage_block_race':
        blocked_race = config.get('blocked_race')
        valid_cards = [c for c in cards if c.get('race') != blocked_race]
        if len(valid_cards) < len(cards):
            print(f"[Boss技能] {config['name']}: 屏蔽了 {len(cards)-len(valid_cards)} 张卡牌的伤害")
            # 重新计算伤害（只计算未屏蔽的牌）
            return sum(c['point'] for c in valid_cards)
        return damage
    
    # 2. 伤害屏蔽 - 攻击力条件
    elif ability_type == 'damage_block_point':
        threshold = config.get('point_threshold', 0)
        condition = config.get('condition', 'gt')
        if condition == 'gt':
            valid_cards = [c for c in cards if c.get('point', 0) <= threshold]
        else:
            valid_cards = [c for c in cards if c.get('point', 0) >= threshold]
        
        if len(valid_cards) < len(cards):
            print(f"[Boss技能] {config['name']}: 屏蔽了攻击力>{threshold}的卡牌")
            return sum(c['point'] for c in valid_cards)
        return damage
    
    # 3. 伤害屏蔽 - 奇偶性
    elif ability_type == 'damage_block_parity':
        parity = config.get('parity')
        if parity == 'even':
            valid_cards = [c for c in cards if c.get('point', 0) % 2 != 0]
        else:
            valid_cards = [c for c in cards if c.get('point', 0) % 2 == 0]
        
        if len(valid_cards) < len(cards):
            print(f"[Boss技能] {config['name']}: 屏蔽了{parity}攻击力的卡牌")
            return sum(c['point'] for c in valid_cards)
        return damage
    
    # 4. 伤害倍率修改
    elif ability_type == 'damage_multiplier':
        multiplier = config.get('multiplier', 1.0)
        modified_damage = int(damage * multiplier)
        print(f"[Boss技能] {config['name']}: 伤害 {damage} × {multiplier} = {modified_damage}")
        return modified_damage
    
    # 5. 牌型加分屏蔽
    elif ability_type == 'pattern_bonus_block':
        modified_damage = damage - pattern_add
        print(f"[Boss技能] {config['name']}: 移除牌型加分 {pattern_add}，伤害 {damage} → {modified_damage}")
        return modified_damage
    
    # 6. 回合限制（前N次出牌无伤害）
    elif ability_type == 'turn_limit':
        if game_state:
            play_count = game_state.get('play_count', 0)
            blocked_turns = config.get('blocked_turns', 0)
            if play_count < blocked_turns:
                print(f"[Boss技能] {config['name']}: 前{blocked_turns}次出牌无效，当前第{play_count+1}次")
                return 0
        return damage
    
    # 7. 牌型历史屏蔽（打出过的牌型无效）
    elif ability_type == 'pattern_history_block':
        if game_state:
            pattern_history = game_state.get('pattern_history', set())
            current_pattern = game_state.get('current_pattern')
            if current_pattern in pattern_history:
                print(f"[Boss技能] {config['name']}: 牌型 {current_pattern} 已使用过，伤害无效")
                return 0
        return damage
    
    return damage


def check_card_count_requirement(ability_id, card_count, game_state=None):
    """
    检查出牌数量是否满足Boss技能要求
    
    Args:
        ability_id: 技能ID
        card_count: 打出的卡牌数量
        game_state: 游戏状态
    
    Returns:
        tuple: (是否满足, 错误信息)
    """
    config = get_ability_config(ability_id)
    if not config:
        return True, None
    
    ability_type = config.get('type')
    
    # 必须出N张牌
    if ability_type == 'card_count_required':
        required = config.get('required_count', 0)
        if card_count != required:
            return False, f"Boss技能要求必须出{required}张牌"
    
    # 前N次必须出M张牌
    elif ability_type == 'early_turn_card_limit':
        if game_state:
            play_count = game_state.get('play_count', 0)
            limited_turns = config.get('limited_turns', 0)
            required_count = config.get('required_count', 0)
            
            if play_count < limited_turns and card_count != required_count:
                return False, f"前{limited_turns}次出牌必须出{required_count}张牌"
    
    return True, None


def get_hand_limit_modifier(ability_id):
    """获取手牌上限修改值"""
    config = get_ability_config(ability_id)
    if config and config.get('type') == 'hand_limit':
        return config.get('hand_limit_change', 0)
    return 0


def is_mana_destroyed(ability_id):
    """检查法力水晶是否被摧毁"""
    config = get_ability_config(ability_id)
    return config and config.get('type') == 'mana_destroy'

# -*- coding: utf-8 -*-
"""
装备规则配置
根据装备描述定义装备生效的条件和效果
完整覆盖所有48个装备
"""

# 牌型常量（与游戏数据mini-game-data.json保持一致）
PATTERN_FLUSH_FIVE = 40001     # 同花五条
PATTERN_FLUSH_FULL = 40002     # 同花葫芦
PATTERN_FIVE = 40003           # 五条
PATTERN_STRAIGHT_FLUSH = 40004 # 同花顺
PATTERN_FOUR = 40005           # 四条
PATTERN_FULL_HOUSE = 40006     # 葫芦
PATTERN_FLUSH = 40007          # 同花
PATTERN_STRAIGHT = 40008       # 顺子
PATTERN_THREE = 40009          # 三连
PATTERN_TWO_PAIR = 40010       # 两对
PATTERN_PAIR = 40011           # 对子
PATTERN_HIGH_CARD = 40012      # 高牌

# 种族常量
RACE_BEAST = 1    # 野兽
RACE_MURLOC = 2   # 鱼人
RACE_DRAGON = 3   # 龙
RACE_MECH = 4     # 机械
RACE_NEUTRAL = 5  # 中立
RACE_WILDCARD = 6 # 全能（融合怪，可当任何种族）

# 装备生效条件配置
# key: 装备ID
# value: {
#   'condition_type': 条件类型
#   'condition_value': 条件值
#   'multiply_bonus': 倍率加成
#   'implement_status': 'done'=已实现, 'partial'=部分实现, 'todo'=待实现
# }

EQUIPAGE_RULES = {
    # ========== 简单条件装备（基础牌型/数量判断）==========
    
    70041: {  # 铜须肖像 - 打出对子牌型时，倍率+15
        'condition_type': 'pattern',
        'condition_value': [PATTERN_PAIR],
        'multiply_bonus': 15,
        'desc': '对子牌型',
        'implement_status': 'done'
    },
    70042: {  # 旅途兑换券 - 打出三连牌型时，倍率+15
        'condition_type': 'pattern',
        'condition_value': [PATTERN_THREE],
        'multiply_bonus': 15,
        'desc': '三连牌型',
        'implement_status': 'done'
    },
    70043: {  # 魅音排萧 - 打出顺子牌型时，倍率+20
        'condition_type': 'pattern',
        'condition_value': [PATTERN_STRAIGHT, PATTERN_STRAIGHT_FLUSH],
        'multiply_bonus': 20,
        'desc': '顺子牌型',
        'implement_status': 'done'
    },
    70044: {  # 携手同线 - 打出同花牌型时，倍率+25
        'condition_type': 'pattern',
        'condition_value': [PATTERN_FLUSH, PATTERN_STRAIGHT_FLUSH, PATTERN_FLUSH_FIVE],
        'multiply_bonus': 25,
        'desc': '同花牌型',
        'implement_status': 'done'
    },
    70045: {  # 新潮眼罩 - 打出5张牌时，倍率+15
        'condition_type': 'card_count',
        'condition_value': 5,
        'multiply_bonus': 15,
        'desc': '打出5张牌',
        'implement_status': 'done'
    },
    
    # ========== 条件倍率装备（依赖游戏状态）==========
    
    70007: {  # 镀金船锚 - 每拥有1金币，攻击力+2
        'condition_type': 'coin_bonus',
        'coin_multiplier': 2,
        'desc': '每1金币+2攻击',
        'implement_status': 'partial'  # 需要读取hero.coin
    },
    70009: {  # 玉珑标签 - 若手牌中只有龙牌，则倍率×10
        'condition_type': 'hand_pure_race',
        'required_race': RACE_DRAGON,
        'multiply_factor': 10,
        'desc': '纯龙手牌×10',
        'implement_status': 'partial'  # 需要检查整个手牌
    },
    70017: {  # 针织阳鳃鱼人 - 若手牌中只有鱼人牌，则倍率×10
        'condition_type': 'hand_pure_race',
        'required_race': RACE_MURLOC,
        'multiply_factor': 10,
        'desc': '纯鱼人手牌×10',
        'implement_status': 'partial'
    },
    70016: {  # 幽影药剂 - 高牌牌型攻击力+1000，手牌上限-2
        'condition_type': 'pattern',
        'condition_value': [PATTERN_HIGH_CARD],
        'attack_bonus': 1000,
        'side_effect': 'hand_limit_-2',
        'desc': '高牌+1000攻击',
        'implement_status': 'partial'
    },
    
    # ========== 特殊攻击力条件装备 ==========
    
    70011: {  # 滑翔龙翼 - 打出攻击力>10的龙牌时，倍率+50
        'condition_type': 'race_point_condition',
        'required_race': RACE_DRAGON,
        'point_condition': 'gt',
        'point_threshold': 10,
        'multiply_bonus': 50,
        'desc': '龙牌攻击>10时+50',
        'implement_status': 'todo'
    },
    70014: {  # 口袋工厂 - 打出攻击力=1的龙牌时，攻击力+50
        'condition_type': 'race_point_condition',
        'required_race': RACE_DRAGON,
        'point_condition': 'eq',
        'point_threshold': 1,
        'attack_bonus': 50,
        'desc': '龙牌攻击=1时+50攻击',
        'implement_status': 'todo'
    },
    70027: {  # 自动机肖像 - 打出攻击力=12的机械牌时，倍率+60
        'condition_type': 'race_point_condition',
        'required_race': RACE_MECH,
        'point_condition': 'eq',
        'point_threshold': 12,
        'multiply_bonus': 60,
        'desc': '机械攻击=12时+60',
        'implement_status': 'todo'
    },
    
    # ========== 历史累积装备（需要维护状态）==========
    
    70001: {  # 全能辅食 - 每打出过1张野兽牌，获得X0.1倍率
        'condition_type': 'history_count',
        'counted_race': RACE_BEAST,
        'multiply_per_count': 0.1,
        'desc': '野兽历史×0.1',
        'implement_status': 'todo'
    },
    70010: {  # 青铜龙时钟 - 每打出过1张龙牌，获得+10攻击力
        'condition_type': 'history_count',
        'counted_race': RACE_DRAGON,
        'attack_per_count': 10,
        'desc': '龙牌历史×10攻击',
        'implement_status': 'todo'
    },
    70018: {  # 黑客鱼人肖像 - 每打出1次顺子，下次顺子+50攻击
        'condition_type': 'pattern_history_count',
        'counted_pattern': [PATTERN_STRAIGHT, PATTERN_STRAIGHT_FLUSH],
        'attack_per_count': 50,
        'desc': '顺子历史×50攻击',
        'implement_status': 'todo'
    },
    70025: {  # 铁炉堡锻砧 - 每获得过1次机械牌，获得X0.5倍率
        'condition_type': 'history_count',
        'counted_race': RACE_MECH,
        'multiply_per_count': 0.5,
        'desc': '机械历史×0.5',
        'implement_status': 'todo'
    },
    70048: {  # 麦迪文之书 - 倍率增加该牌型在本次旅程中已打出的次数
        'condition_type': 'pattern_history_count_self',
        'desc': '当前牌型历史次数',
        'implement_status': 'todo'
    },
    
    # ========== 倍率乘法装备 ==========
    
    70026: {  # 摇滚音乐盒 - 倍率×手牌中机械牌数量
        'condition_type': 'hand_race_count_multiply',
        'required_race': RACE_MECH,
        'desc': '倍率×机械手牌数',
        'implement_status': 'todo'
    },
    70035: {  # 瓦德拉肯风铃 - 若牌型在本场战斗使用过，倍率×3
        'condition_type': 'pattern_used_in_battle',
        'multiply_factor': 3,
        'desc': '重复牌型×3',
        'implement_status': 'todo'
    },
    70036: {  # 强能魔镜 - 每拥有1个大饰品，倍率×3
        'condition_type': 'big_equipage_count',
        'multiply_per_count': 3,
        'desc': '每个大饰品×3',
        'implement_status': 'todo'
    },
    70037: {  # 召唤号角 - 倍率×打出的种族数量
        'condition_type': 'race_type_count',
        'desc': '倍率×种族数',
        'implement_status': 'todo'
    },
    
    # ========== 弃牌相关装备 ==========
    
    70002: {  # 幸运猫咪 - 每弃掉1张野兽，结算时每张野兽+2攻击
        'condition_type': 'discard_history',
        'counted_race': RACE_BEAST,
        'attack_bonus_per_discard': 2,
        'desc': '弃野兽→野兽+2攻击',
        'implement_status': 'todo'
    },
    70008: {  # 回收标签 - 每弃掉1张野兽，获得X0.1倍率
        'condition_type': 'discard_history',
        'counted_race': RACE_BEAST,
        'multiply_per_discard': 0.1,
        'desc': '弃野兽×0.1',
        'implement_status': 'todo'
    },
    70022: {  # 芬利的头盔 - 每弃掉1张鱼人，下次出牌倍率+20
        'condition_type': 'discard_history',
        'counted_race': RACE_MURLOC,
        'multiply_per_discard': 20,
        'desc': '弃鱼人+20倍率',
        'implement_status': 'todo'
    },
    
    # ========== 攻击力结算相关 ==========
    
    70003: {  # 猛虎雕像 - 野兽牌攻击力结算两次
        'condition_type': 'race_double_damage',
        'affected_race': RACE_BEAST,
        'desc': '野兽伤害×2',
        'implement_status': 'todo'
    },
    70032: {  # 达卡莱肖像 - 机械牌攻击力结算两次
        'condition_type': 'race_double_damage',
        'affected_race': RACE_MECH,
        'desc': '机械伤害×2',
        'implement_status': 'todo'
    },
    70013: {  # 参训证书 - 打出龙牌时，将最低攻击力添加至倍率
        'condition_type': 'min_point_to_multiply',
        'required_race': RACE_DRAGON,
        'desc': '龙最低攻击→倍率',
        'implement_status': 'todo'
    },
    70019: {  # 鱼的肖像 - 打出鱼人时，获得上次所有鱼人攻击力总和
        'condition_type': 'last_play_race_sum',
        'required_race': RACE_MURLOC,
        'desc': '上次鱼人攻击总和',
        'implement_status': 'todo'
    },
    70020: {  # 鱼人语实用手册 - 每只鱼人攻击+手牌中最高鱼人攻击
        'condition_type': 'hand_max_race_point',
        'required_race': RACE_MURLOC,
        'desc': '鱼人+手牌最高鱼人攻击',
        'implement_status': 'todo'
    },
    
    # ========== 牌库操作装备 ==========
    
    70004: {  # 牺牲祭坛 - 每弃1张野兽，弃牌库中1张其他类型牌
        'condition_type': 'deck_manipulation',
        'desc': '弃野兽→弃其他1张',
        'implement_status': 'todo'
    },
    70005: {  # 科多兽皮袋 - 每弃1张野兽，牌库添加2张相同野兽
        'condition_type': 'deck_manipulation',
        'desc': '弃野兽→加2张相同',
        'implement_status': 'todo'
    },
    70024: {  # 鲍勃摇头玩偶 - 攻击力<3的鱼人从牌库移除
        'condition_type': 'deck_filter',
        'desc': '移除攻击<3鱼人',
        'implement_status': 'todo'
    },
    70030: {  # 电磁装置 - 每次抽牌前，获得随机机械加入手牌至上限
        'condition_type': 'before_draw_add_cards',
        'desc': '抽牌前加机械至上限',
        'implement_status': 'todo'
    },
    70038: {  # 映象吊坠 - 将2张融合怪洗入牌库
        'condition_type': 'deck_add_joker',
        'joker_race': RACE_WILDCARD,  # race=6的融合怪
        'joker_count': 2,
        'desc': '加2张万能牌(race=6融合怪)',
        'implement_status': 'todo'
    },
    
    # ========== 资源获取装备 ==========
    
    70006: {  # 泣血之心 - 受伤后抽3张牌，弃非野兽牌
        'condition_type': 'after_damage_draw',
        'desc': '受伤抽3张弃非野兽',
        'implement_status': 'todo'
    },
    70012: {  # 走私商肖像 - 打出龙牌后，最高攻击龙牌回手
        'condition_type': 'after_play_return_card',
        'desc': '龙牌后最高龙回手',
        'implement_status': 'todo'
    },
    70015: {  # 慷慨护符 - 打出攻击>10龙牌获得2金币
        'condition_type': 'play_card_gain_coin',
        'desc': '龙>10获得2币',
        'implement_status': 'todo'
    },
    70021: {  # 召唤之球 - 打出鱼人后抽1张鱼人
        'condition_type': 'after_play_draw_race',
        'desc': '鱼人后抽1鱼人',
        'implement_status': 'todo'
    },
    70028: {  # 调酒机器人的油壶 - 每次弃牌后，获得2张本次最高机械牌
        'condition_type': 'after_discard_add_cards',
        'desc': '弃牌后加2张最高机械',
        'implement_status': 'todo'
    },
    70029: {  # 布林顿的太阳镜 - 对子/三连含机械，获得其复制
        'condition_type': 'pattern_race_duplicate',
        'desc': '对子/三连机械→复制',
        'implement_status': 'todo'
    },
    70031: {  # 黄金残片 - 出牌含机械获得+5金币
        'condition_type': 'play_race_gain_coin',
        'desc': '含机械+5币',
        'implement_status': 'todo'
    },
    70039: {  # 点金补给 - 战斗结束获得4金币
        'condition_type': 'after_battle_coin',
        'coin_gain': 4,
        'desc': '战斗结束+4币',
        'implement_status': 'todo'
    },
    70034: {  # 黄金吊坠 - 战斗结算后，每5金币额外获得1金币
        'condition_type': 'after_battle_coin_multiply',
        'coin_threshold': 5,
        'coin_gain': 1,
        'desc': '每5币+1币',
        'implement_status': 'todo'
    },
    
    # ========== 牌型修改装备 ==========
    
    70023: {  # 帕格的鱼竿 - 奇偶序列也作为顺子（1,3,5,7,9）
        'condition_type': 'pattern_rule_change',
        'desc': '奇偶序列=顺子',
        'implement_status': 'todo'
    },
    70046: {  # 馆长标签 - 凑同花时种族合并（野兽≈鱼人，龙≈机械）
        'condition_type': 'race_merge',
        'merge_groups': [[RACE_BEAST, RACE_MURLOC], [RACE_DRAGON, RACE_MECH]],
        'desc': '种族合并',
        'implement_status': 'todo'
    },
    
    # ========== 累积倍率装备 ==========
    
    70047: {  # 魔法路标 - 每次出牌+3倍率，每次弃牌-3倍率
        'condition_type': 'accumulate_multiply',
        'play_bonus': 3,
        'discard_penalty': -3,
        'desc': '出牌+3/弃牌-3',
        'implement_status': 'todo'
    },
    
    # ========== 商店/售卖相关 ==========
    
    70033: {  # 诈骗犯肖像 - 售出后下个首领技能不生效
        'condition_type': 'sell_effect',
        'desc': '售出→下个boss无技能',
        'implement_status': 'todo'
    },
    70040: {  # 纪念品货架 - 每次商店第一个饰品免费
        'condition_type': 'shop_discount',
        'desc': '第一个饰品免费',
        'implement_status': 'todo'
    },
}


def get_equipage_bonus(equipage_id, pattern_id, cards, game_state=None):
    """
    获取装备在当前条件下的倍率加成
    
    Args:
        equipage_id: 装备ID
        pattern_id: 当前牌型ID
        cards: 打出的卡牌列表
        game_state: 游戏状态（用于特殊装备）
    
    Returns:
        int: 倍率加成值，0表示不生效
    """
    rule = EQUIPAGE_RULES.get(equipage_id)
    if not rule:
        return 0
    
    condition_type = rule.get('condition_type')
    
    # 条件1: 特定牌型才生效
    if condition_type == 'pattern':
        required_patterns = rule.get('condition_value', [])
        if pattern_id in required_patterns:
            return rule.get('multiply_bonus', 0)
        return 0
    
    # 条件2: 打出特定数量的牌才生效
    elif condition_type == 'card_count':
        required_count = rule.get('condition_value', 0)
        if len(cards) == required_count:
            return rule.get('multiply_bonus', 0)
        return 0
    
    # 条件3: 特殊效果（暂不实现）
    elif condition_type == 'special':
        # TODO: 实现特殊装备效果
        return 0
    
    return 0


def get_equipage_description(equipage_id):
    """
    获取装备条件描述
    
    Args:
        equipage_id: 装备ID
    
    Returns:
        str: 装备条件描述，如"对子牌型"
    """
    rule = EQUIPAGE_RULES.get(equipage_id)
    if rule:
        return rule.get('desc', '未知条件')
    return '无特殊条件'


def is_special_equipage(equipage_id):
    """
    判断是否是特殊装备（需要额外逻辑处理）
    
    Args:
        equipage_id: 装备ID
    
    Returns:
        bool: True表示是特殊装备
    """
    rule = EQUIPAGE_RULES.get(equipage_id)
    if rule:
        return rule.get('condition_type') == 'special'
    return False

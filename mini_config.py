#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
mini-game 配置文件
包含URL配置、请求头等全局配置
"""

# ================================
# API 地址配置
# ================================
GAME_TYPE_SELECT_URL = "https://webapi.blizzard.cn/hs-finley-card/trips/type"
TRIPS_LIST_URL = "https://webapi.blizzard.cn/hs-finley-card/trips"
GAME_START_URL = "https://webapi.blizzard.cn/hs-finley-card/trips/start"
GAME_CONTINUE_URL = "https://webapi.blizzard.cn/hs-finley-card/trips/continue"
BATTLE_START_URL = "https://webapi.blizzard.cn/hs-finley-card/ccc-battle/game/start"
SETTLE_URL = "https://webapi.blizzard.cn/hs-finley-card/ccc-battle/game/settle"
SHOP_BUY_URL = "https://webapi.blizzard.cn/hs-finley-card/trips/levels/equipages/buy"
LEVEL_COMPLETE_URL = "https://webapi.blizzard.cn/hs-finley-card/trips/levels/complete"
CARDS_SELECT_URL = "https://webapi.blizzard.cn/hs-finley-card/trips/levels/cards/select"
CARDS_FOLD_URL = "https://webapi.blizzard.cn/hs-finley-card/trips/levels/cards/fold"

# ================================
# HTTP 请求配置
# ================================
DEFAULT_HEADERS = {
    "User-Agent": "Hearthstone",
    "Content-Type": "application/json",
}

# ================================
# 配置文件路径
# ================================
CONFIG_FILE = "mini_config.json"

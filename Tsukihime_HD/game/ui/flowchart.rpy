## ==============================================================================
## ui/flowchart.rpy - 100% Truth-Verified Tsukihime 5-Route Flowchart & Jump
## Every label, branch_label, thumbnail, and preset state verified against 0.txt
## ==============================================================================

init -2 python:
    # Verified canonical nodes: branch_label is the exact `fXX` label for jump-and-continue!
    FLOWCHART_NODES = [
        # --- 序章与共通 (COMMON & PROLOGUE) ---
        {
            "id": "com_00", "cat": "common", "day": "序章 · 割草之夏",
            "title": "伤痕、直死与魔术之镜", "sub": "PROLOGUE · THE BLUE GLASSES",
            "seen_label": "s20", "branch_label": "f20", "mode": "continue",
            "thumb": "images/bg/cmo_01.webp", "cast": "远野志贵、苍崎青子",
            "desc": "八年前的事故后，少年看到了布满世界的黑线。在夏末的城郊草原上，红发魔术使苍崎青子赐予了封印魔眼的眼镜与活下去的约定。",
            "branch_info": "全作起点 · 之后进入第一日晨曦分歧（教室 / 中庭）。",
            "preset": {},
        },
        {
            "id": "com_01", "cat": "common", "day": "DAY 01 · 教室",
            "title": "翻转的日常与挚友有彦", "sub": "DAY 01 · CLASSROOM MORNING",
            "seen_label": "s21", "branch_label": "f21", "mode": "continue",
            "thumb": "images/bg/bg_06a.webp", "cast": "远野志贵、乾有彦",
            "desc": "清晨早早来到教室与死党乾有彦闲谈。寄宿在有间家八年的志贵，即将收到返回远野本家的通知。",
            "branch_info": "偏秋叶分支入口 · 午休可决定食堂或走廊行动。",
            "preset": {},
        },
        {
            "id": "com_02", "cat": "common", "day": "DAY 01 · 中庭",
            "title": "中庭邂逅 · 希耶尔学姐", "sub": "DAY 01 · COURTYARD ENCOUNTER",
            "seen_label": "s22", "branch_label": "f22", "mode": "continue",
            "thumb": "images/cg/cel_e01.webp", "cast": "远野志贵、希耶尔",
            "desc": "循着敲打声走进林荫道中庭，遇见正蹲在地上用铁锤修理花架的三年级学姐希耶尔。",
            "branch_info": "希耶尔好感关键起点 · 开启后续茶道室路线交集。",
            "preset": {},
        },
        {
            "id": "com_03", "cat": "common", "day": "DAY 01 · 归途",
            "title": "夕阳十字路与弓塚五月", "sub": "DAY 01 · SUNSET INTERSECTION",
            "seen_label": "s35", "branch_label": "f35", "mode": "continue",
            "thumb": "images/bg/bg_01b.webp", "cast": "远野志贵、弓塚五月",
            "desc": "放学走出校门，在斜阳笼罩的十字路口偶遇同班同学弓塚五月，开启前往远野宅邸的归途。",
            "branch_info": "提升五月伏笔（flg6）并衔接到远野本家正门。",
            "preset": {"akiha_regard": 2},
        },
        {
            "id": "com_04", "cat": "common", "day": "DAY 01 · 远野宅邸",
            "title": "坡道洋馆与阔别八年的重逢", "sub": "DAY 01 · TOHNO MANSION",
            "seen_label": "s41", "branch_label": "f41", "mode": "continue",
            "thumb": "images/bg/bg_32b.webp", "cast": "远野志贵、翡翠、琥珀、远野秋叶",
            "desc": "登上坡道来到宏伟森严的远野宅邸，重逢当家妹妹秋叶与双子侍女翡翠、琥珀。",
            "branch_info": "远野本家篇开端 · 晚饭后决定夜间行动与表里线分水岭（保留秋叶/翡翠分支）。",
            "preset": {"akiha_regard": 2, "hisui_regard": 2, "flg6": 1},
        },
        {
            "id": "com_05", "cat": "common", "day": "DAY 01 · 深夜分水岭",
            "title": "表线与里线的命运十字路", "sub": "DAY 01 · NEAR / FAR SIDE GATE",
            "seen_label": "s46", "branch_label": "f46", "mode": "continue",
            "thumb": "images/bg/bg_40d.webp", "cast": "远野志贵",
            "desc": "宅邸的第一夜，窗外传来异样的犬吠与骚动。是否推门出去确认情形，将把命运彻底劈开为「表线」与「里线」。",
            "branch_info": "核心分水岭 ·【去看看情形】进爱尔奎特线，【老实睡觉】默认进秋叶线（表线通关后开放；翡翠/琥珀/希耶尔需从前序分支进入）。",
            "preset": {"akiha_regard": 3, "flg6": 1},
        },
        {
            "id": "com_06", "cat": "common", "day": "DAY 02 · 表线序幕",
            "title": "直死魔眼之梦与白昼冲动", "sub": "DAY 02 · EYES OF DEATH PERCEPTION",
            "seen_label": "s51", "branch_label": "f51", "mode": "continue",
            "thumb": "images/bg/bg_22b.webp", "cast": "远野志贵、爱尔奎特",
            "desc": "梦中回想起青子老师关于「线」的教诲。表线第二日的学园日常背后，决定命运的邂逅正悄然逼近。",
            "branch_info": "表线第二日入口 · 通往第五节课后的商业街十七分割（保留进入爱尔奎特/希耶尔双线条件）。",
            "preset": {"ark_regard": 3, "ciel_regard": 3},
        },
        {
            "id": "com_07", "cat": "common", "day": "DAY 02 · 十七分割",
            "title": "阳台的乌鸦与致命杀意", "sub": "DAY 02 · SEVENTEEN PIECES",
            "seen_label": "s65", "branch_label": "f65", "mode": "continue",
            "thumb": "images/cg/ark_e01.webp", "cast": "远野志贵、爱尔奎特",
            "desc": "第五节古文课的窗外落下一只乌鸦。早退步入商业街的志贵，在金发白衣少女擦肩的瞬间被不可遏制的杀意彻底吞噬。",
            "branch_info": "表线第二日核心转折节点，之后进入表线第三日主线。",
            "preset": {"ark_regard": 3, "ciel_regard": 3},
        },

        # --- 表线 · 爱尔奎特线 (ARCUEID ROUTE) ---
        {
            "id": "arc_01", "cat": "arc", "day": "DAY 03 · 爱尔奎特线",
            "title": "雨过天晴与不死的真祖", "sub": "DAY 03 · RESURRECTION",
            "seen_label": "s69", "branch_label": "f69", "mode": "continue",
            "thumb": "images/bg/bg_20a.webp", "cast": "远野志贵、爱尔奎特",
            "desc": "从血腥噩梦般的昏沉中醒来，雨已停歇。在通往街区的道路上，本已被十七分割的少女正含笑迎面走来。",
            "branch_info": "爱尔奎特线第三日主干 · 真祖问责与护卫同盟开端。",
            "preset": {"ark_regard": 3, "flg6": 1},
        },
        {
            "id": "arc_02", "cat": "arc", "day": "DAY 03 · 血之誓约",
            "title": "酒店护卫与尼禄的阴影", "sub": "DAY 03 · GUARDIAN PACT",
            "seen_label": "s81", "branch_label": "f81", "mode": "continue",
            "thumb": "images/bg/bg_19b.webp", "cast": "远野志贵、爱尔奎特",
            "desc": "既已许下约定便不能反悔。志贵守候在苍白沉睡的爱尔奎特身旁，而二十七祖尼禄·卡欧斯的黑兽已在夜幕中包围酒店。",
            "branch_info": "表线第三日酒店分支 · 后续选项若选择回家将进入 Bad End。",
            "preset": {"ark_regard": 4, "flg6": 1},
        },
        {
            "id": "arc_03", "cat": "arc", "day": "DAY 03 · 死斗",
            "title": "贯彻信念 · 直面混沌之兽", "sub": "DAY 03 · AGAINST CHAOS",
            "seen_label": "s87", "branch_label": "f87", "mode": "continue",
            "thumb": "images/cg/nero_e04.webp", "cast": "远野志贵、爱尔奎特、尼禄·卡欧斯",
            "desc": "回想起老师的话语，志贵抛开迷惘决定留在爱尔奎特身边，向拥有六百六十六只魔兽的死徒尼禄·卡欧斯发起殊死反击。",
            "branch_info": "第三日与尼禄·卡欧斯的战斗节点。",
            "preset": {"ark_regard": 3, "flg6": 1},
        },
        {
            "id": "arc_04", "cat": "arc", "day": "DAY 04 · 同行",
            "title": "无吸血鬼气息的公寓与重聚", "sub": "DAY 04 · THE WHITE ROOM",
            "seen_label": "s94", "branch_label": "f94", "mode": "continue",
            "thumb": "images/bg/bg_28b.webp", "cast": "远野志贵、爱尔奎特",
            "desc": "清晨在爱尔奎特的酒店房间醒来，两人开始正式联手追查潜伏在三咲町的「蛇」——转生无限者罗阿。",
            "branch_info": "第三日酒店战后续 · 通往第四日爱尔奎特线（若已触发第三日街头相遇旗标 flg2 则可转向希耶尔线）。",
            "preset": {"ark_regard": 5, "flg6": 1},
        },
        {
            "id": "arc_05", "cat": "arc", "day": "DAY 05 · 约会前奏",
            "title": "晨光苏醒与城中搜查", "sub": "DAY 05 · MORNING LIGHT",
            "seen_label": "s108", "branch_label": "f108", "mode": "continue",
            "thumb": "images/bg/bg_33d.webp", "cast": "远野志贵、爱尔奎特",
            "desc": "在远野家感受着清晨阳光醒来。围绕爱尔奎特的秘密与罗阿的线索逐渐明朗。",
            "branch_info": "爱尔奎特线第五日主干。",
            "preset": {"ark_regard": 6, "flg6": 1},
        },
        {
            "id": "arc_06", "cat": "arc", "day": "DAY 07 · 回忆之庭",
            "title": "旧日的游乐场与吸血冲动", "sub": "DAY 07 · FORGOTTEN GARDEN",
            "seen_label": "s143", "branch_label": "f143", "mode": "continue",
            "thumb": "images/bg/bg_47.webp", "cast": "远野志贵、爱尔奎特",
            "desc": "梦境掠过幼年宽广的宅邸与庭院。醒来后的第七日，爱尔奎特被压抑的吸血冲动与两人日益深厚的情愫正面碰撞。",
            "branch_info": "爱尔奎特线第七日主线。",
            "preset": {"ark_regard": 10, "flg6": 1},
        },
        {
            "id": "arc_07", "cat": "arc", "day": "DAY 09 · 纯白之伤",
            "title": "鸟鸣清晨与宿命倒计时", "sub": "DAY 09 · EVE OF FATE",
            "seen_label": "s162", "branch_label": "f162", "mode": "continue",
            "thumb": "images/cg/ark_e04.webp", "cast": "远野志贵、爱尔奎特",
            "desc": "清风与鸟鸣穿过敞开的窗户。罗阿的真身与爱尔奎特隐瞒的真相即将揭晓。",
            "branch_info": "通向校舍决战与最终夜的关键分支。",
            "preset": {"ark_regard": 12, "flg6": 1},
        },
        {
            "id": "arc_08", "cat": "arc", "day": "DAY 11 · 最终夜",
            "title": "冲向宿敌 · 千年宿怨的终结", "sub": "DAY 11 · FINAL CONFRONTATION",
            "seen_label": "s194", "branch_label": "f194", "mode": "continue",
            "thumb": "images/bg/cmo_14.webp", "cast": "远野志贵、爱尔奎特、希耶尔、罗阿",
            "desc": "被翡翠唤醒后的最终之日。所有的因果与死线都汇聚于月夜校舍。",
            "branch_info": "爱尔奎特线最终日节点，直通 TRUE / GOOD 结局分歧。",
            "preset": {"ark_regard": 16, "flg6": 1},
        },
        {
            "id": "arc_09", "cat": "arc", "day": "EPILOGUE · TRUE END",
            "title": "爱尔奎特 TRUE END · 月姬", "sub": "ARCUEID TRUE · MOON PRINCESS",
            "seen_label": "s52a", "branch_label": "f52", "mode": "continue",
            "thumb": "images/cg/ark_e10.webp", "cast": "远野志贵、爱尔奎特",
            "desc": "罗阿伏诛，深秋步入尾声。在燃烧般的黄昏教室里，少年静静履行承诺，仰望那轮永不褪色的苍蓝明月直到天明。",
            "branch_info": "爱尔奎特线真结局（连播 s52 前奏、s52a 终章与 ED）。",
            "preset": {"ark_regard": 19},
        },
        {
            "id": "arc_10", "cat": "arc", "day": "EPILOGUE · GOOD END",
            "title": "爱尔奎特 GOOD END · 黎明之月", "sub": "ARCUEID GOOD · DAWN MOON",
            "seen_label": "s53a", "branch_label": "f53", "mode": "continue",
            "thumb": "images/cg/ark_e02.webp", "cast": "远野志贵、爱尔奎特",
            "desc": "无法忘记那个金发少女的约定。在澄澈无云的苍空下，跨越了永眠宿命的两人再度牵起双手，迈向未知的新天地。",
            "branch_info": "爱尔奎特线好结局（连播 s53 前奏、s53a 终章与 ED）。",
            "preset": {"ark_regard": 19},
        },

        # --- 表线 · 希耶尔线 (CIEL ROUTE) ---
        {
            "id": "ciel_01", "cat": "ciel", "day": "DAY 05 · 希耶尔线",
            "title": "晨光分化 · 代行者的暗面", "sub": "DAY 05 · EXECUTOR OF THE CHURCH",
            "seen_label": "s200", "branch_label": "f200", "mode": "continue",
            "thumb": "images/cg/cel_e02a.webp", "cast": "远野志贵、希耶尔",
            "desc": "正式踏入希耶尔个人线。温和亲切的三年级学姐背后，埋藏着圣堂教会埋葬机关代行者的沉重身份。",
            "branch_info": "希耶尔线第五日正式入口（含 flgE 路线旗标）。",
            "preset": {"ark_regard": 3, "ciel_regard": 6, "flg2": 1},
        },
        {
            "id": "ciel_02", "cat": "ciel", "day": "DAY 07 · 灼热之雨",
            "title": "爱与罪责 · 学姐的告白", "sub": "DAY 07 · SCORCHING RAIN",
            "seen_label": "s260", "branch_label": "f260", "mode": "continue",
            "thumb": "images/cg/cel_e03a.webp", "cast": "远野志贵、希耶尔、爱尔奎特",
            "desc": "灼热的雨中梦境与纷乱的情感。希耶尔与爱尔奎特的对立逐渐浮出水面，志贵直面学姐深藏心底的罪业。",
            "branch_info": "希耶尔线第七日主线入口。",
            "preset": {"ark_regard": 3, "ciel_regard": 11, "flgE": 1, "flg2": 1},
        },
        {
            "id": "ciel_03", "cat": "ciel", "day": "DAY 09 · 阴暗八年",
            "title": "罗阿的残响与第七圣典", "sub": "DAY 09 · EIGHT YEARS IN SHADOW",
            "seen_label": "s273", "branch_label": "f273", "mode": "continue",
            "thumb": "images/cg/cel_e05a.webp", "cast": "远野志贵、希耶尔",
            "desc": "潜藏在黑暗角落八年的罗阿宿魂开始侵蚀志贵。希耶尔举起第七圣典，踏上赎罪与斩断轮回的战场。",
            "branch_info": "希耶尔线第九日主线入口。",
            "preset": {"ark_regard": 3, "ciel_regard": 11, "flgE": 1, "flg2": 1},
        },
        {
            "id": "ciel_04", "cat": "ciel", "day": "DAY 10 · 惊醒",
            "title": "被侵蚀的理智与最后的抉择", "sub": "DAY 10 · EROSION OF SANITY",
            "seen_label": "s284", "branch_label": "f284", "mode": "continue",
            "thumb": "images/cg/cel_e07a.webp", "cast": "远野志贵、希耶尔、爱尔奎特",
            "desc": "如弹簧人偶般从梦魇中惊醒，体内的罗阿人格日益狂暴。校园与夜街之上，三人的宿命走向终局对撞。",
            "branch_info": "希耶尔线第十日主线，通向最终日分支。",
            "preset": {"ark_regard": 3, "ciel_regard": 12, "flgE": 1, "flg2": 1},
        },
        {
            "id": "ciel_05", "cat": "ciel", "day": "DAY 12 · 黎明前夕",
            "title": "空荡的房间与最终审判", "sub": "DAY 12 · FINAL JUDGMENT",
            "seen_label": "s307", "branch_label": "f307", "mode": "continue",
            "thumb": "images/cg/cel_e08.webp", "cast": "远野志贵、希耶尔、爱尔奎特",
            "desc": "希耶尔不辞而别，房间骤然空荡。为了终结一切悲剧，志贵追向等待着最终审判的战地。",
            "branch_info": "希耶尔线最终日入口，根据好感与选择进入 TRUE / GOOD 双结局。",
            "preset": {"ark_regard": 3, "ciel_regard": 14, "flgE": 1, "flg2": 1},
        },
        {
            "id": "ciel_06", "cat": "ciel", "day": "EPILOGUE · TRUE END",
            "title": "希耶尔 TRUE END · 日光", "sub": "CIEL TRUE · SUNLIGHT",
            "seen_label": "s310", "branch_label": "f310", "mode": "continue",
            "thumb": "images/cg/cel_e09.webp", "cast": "远野志贵、希耶尔",
            "desc": "斩断诅咒与不死的轮回，不再被黑夜与罪恶束缚。沐浴在久违的温暖日光下，两人迎来了真正属于彼此的明天。",
            "branch_info": "希耶尔线真结局（含完整终章与 ED）。",
            "preset": {"ark_regard": 3, "ciel_regard": 14, "flgE": 1},
        },
        {
            "id": "ciel_07", "cat": "ciel", "day": "EPILOGUE · GOOD END",
            "title": "希耶尔 GOOD END · 白昼之梦", "sub": "CIEL GOOD · DAYDREAM",
            "seen_label": "s308", "branch_label": "f308", "mode": "continue",
            "thumb": "images/cg/cel_f02.webp", "cast": "远野志贵、希耶尔、爱尔奎特",
            "desc": "谁都不愿放手的奇迹结局。学姐与吸血姬围绕着志贵展开喧闹又温馨的奇妙日常，往复不止。",
            "branch_info": "希耶尔线好结局（含完整终章与 ED）。",
            "preset": {"ark_regard": 3, "ciel_regard": 14, "flgE": 1},
        },

        # --- 里线 · 秋叶线 (AKIHA ROUTE) ---
        {
            "id": "aki_01", "cat": "akiha", "day": "DAY 01 · 里线入口",
            "title": "未曾踏出的夜晚 · 远野家深渊", "sub": "FAR SIDE · SLEEPLESS NIGHT",
            "seen_label": "s48", "branch_label": "f48", "mode": "continue",
            "thumb": "images/bg/bg_40d.webp", "cast": "远野志贵、远野秋叶",
            "desc": "选择留在床上无视窗外犬吠，没有遇见真祖的志贵，由此踏入远野宅邸尘封八年的禁忌与血脉暗面。",
            "branch_info": "秋叶向里线起始节点。",
            "preset": {"akiha_regard": 3, "flg6": 1},
        },
        {
            "id": "aki_02", "cat": "akiha", "day": "DAY 03 · 盛夏幻影",
            "title": "酷暑之夏与弓塚五月的异变", "sub": "DAY 03 · SUMMER MIRAGE",
            "seen_label": "s235", "branch_label": "f235", "mode": "continue",
            "thumb": "images/bg/cmo_19.webp", "cast": "远野志贵、远野秋叶、弓塚五月",
            "desc": "遥远酷暑的蝉鸣回忆掠过脑海。里线第三日，悄然蔓延的吸血怪异正步步逼近身边的同班少女弓塚五月。",
            "branch_info": "里线第三日主干 · 弓塚五月分支与宅邸事件展开。",
            "preset": {"akiha_regard": 4, "flgP": 1, "flg6": 1},
        },
        {
            "id": "aki_03", "cat": "akiha", "day": "DAY 04 · 茜之兆",
            "title": "强光惊醒与秋叶的秘密", "sub": "DAY 04 · CRIMSON OMEN",
            "seen_label": "s305", "branch_label": "f305", "mode": "continue",
            "thumb": "images/cg/aki_e01.webp", "cast": "远野志贵、远野秋叶",
            "desc": "在强光下睁开双眼。作为远野家当代家主的妹妹秋叶，高傲冷静的外表之下隐藏着以红发为代价的血脉诅咒。",
            "branch_info": "秋叶线第四日主线节点。",
            "preset": {"akiha_regard": 5, "flgP": 1, "flg6": 1},
        },
        {
            "id": "aki_04", "cat": "akiha", "day": "DAY 05 · 剧痛苏醒",
            "title": "远野血脉与反转冲动", "sub": "DAY 05 · BLOOD OF TOHNO",
            "seen_label": "s325", "branch_label": "f325", "mode": "continue",
            "thumb": "images/cg/aki_e03.webp", "cast": "远野志贵、远野秋叶",
            "desc": "伴随剧痛在清晨苏醒，志贵正式锁定秋叶个人线。兄妹之间跨越八年时光的羁绊与远野家狂血开始正面交锋。",
            "branch_info": "秋叶个人线正式分支起点（f325）。",
            "preset": {"akiha_regard": 6, "flgP": 1, "flg6": 1},
        },
        {
            "id": "aki_05", "cat": "akiha", "day": "DAY 08 · 红发掠夺",
            "title": "秋叶的真相与炽热一夜", "sub": "DAY 08 · VERMILION TRUTH",
            "seen_label": "s361", "branch_label": "f361", "mode": "continue",
            "thumb": "images/cg/aki_e09.webp", "cast": "远野志贵、远野秋叶",
            "desc": "淡薄晨光中醒来，历经贫血与动荡的志贵愈发靠近秋叶拼命隐瞒的「槛发」真相与生命共享的秘密。",
            "branch_info": "秋叶线第八日主线节点。",
            "preset": {"akiha_regard": 8, "flgP": 1, "flg6": 1},
        },
        {
            "id": "aki_06", "cat": "akiha", "day": "DAY 10 · 庭院丝带",
            "title": "远野四季与八年前的哭泣", "sub": "DAY 10 · RIBBON IN THE GARDEN",
            "seen_label": "s365", "branch_label": "f365", "mode": "continue",
            "thumb": "images/bg/cmo_20.webp", "cast": "远野志贵、远野秋叶、远野四季",
            "desc": "无人的庭院里，幼年秋叶泣不成声地道歉。被替换的兄长身份、产土神之血与地下牢狱的真相彻底揭晓。",
            "branch_info": "秋叶线第十日主线节点。",
            "preset": {"akiha_regard": 10, "flgP": 1, "flg6": 1},
        },
        {
            "id": "aki_07", "cat": "akiha", "day": "DAY 12 · 最终夜",
            "title": "他人的梦与生死的抉择", "sub": "DAY 12 · SOMEONE ELSE'S DREAM",
            "seen_label": "s375", "branch_label": "f375", "mode": "continue",
            "thumb": "images/cg/aki_e07a.webp", "cast": "远野志贵、远野秋叶、远野四季",
            "desc": "在梦中窥见了属于远野四季的残酷往事。面临彻底红赤化的秋叶，志贵必须做出最惨烈也最温柔的抉择。",
            "branch_info": "秋叶线最终日入口，通向 TRUE / NORMAL 双结局。",
            "preset": {"akiha_regard": 11, "flgP": 1, "flg6": 1},
        },
        {
            "id": "aki_08", "cat": "akiha", "day": "EPILOGUE · TRUE END",
            "title": "秋叶 TRUE END · 苍之月", "sub": "AKIHA TRUE · BLUE MOON",
            "seen_label": "s385", "branch_label": "f385", "mode": "continue",
            "thumb": "images/cg/aki_f02.webp", "cast": "远野志贵、远野秋叶",
            "desc": "死亡绝非救赎。将一半生命归还给妹妹后，秋叶独自站在坡道洋馆前，坚信兄长终会归来，永远等待下去。",
            "branch_info": "秋叶线真结局（含完整终章与 ED）。",
            "preset": {"akiha_regard": 12, "flgP": 1},
        },
        {
            "id": "aki_09", "cat": "akiha", "day": "EPILOGUE · NORMAL END",
            "title": "秋叶 NORMAL END · 远方的苇莺", "sub": "AKIHA NORMAL · DISTANT WARBLER",
            "seen_label": "s384", "branch_label": "f384", "mode": "continue",
            "thumb": "images/cg/aki_e08.webp", "cast": "远野志贵、远野秋叶",
            "desc": "为了有一天当秋叶再度睁开双眼时，能够用一句稀松平常的「嗨」去迎接她，少年选择带着希望继续活下去。",
            "branch_info": "秋叶线普通结局（原版官方定名 Normal End，含完整终章、ED 与知得留授课）。",
            "preset": {"akiha_regard": 12, "flgP": 1},
        },

        # --- 里线 · 翡翠线 (HISUI ROUTE) ---
        {
            "id": "his_01", "cat": "hisui", "day": "DAY 04 · 翡翠线",
            "title": "金属门扉与沉寂的侍女", "sub": "DAY 04 · SILENT MAID",
            "seen_label": "s315", "branch_label": "f315", "mode": "continue",
            "thumb": "images/cg/his_e01.webp", "cast": "远野志贵、翡翠",
            "desc": "推开沉重的铁门回到宅邸。总是一丝不苟、沉默克制的专属侍女翡翠，眼神深处似乎始终藏着无法言说的秘密。",
            "branch_info": "翡翠线第四日分支节点。",
            "preset": {"hisui_regard": 4, "akiha_regard": 1, "flg6": 1},
        },
        {
            "id": "his_02", "cat": "hisui", "day": "DAY 05 · 欢迎酒宴",
            "title": "翡翠个人线 · 微醺之夜", "sub": "DAY 05 · MANSION BANQUET",
            "seen_label": "s323", "branch_label": "f323", "mode": "continue",
            "thumb": "images/cg/his_e02.webp", "cast": "远野志贵、翡翠、琥珀、远野秋叶",
            "desc": "客厅里的欢迎会演变成酒宴，不胜酒力的翡翠渐渐露出罕见的破绽。自此正式锁定翡翠个人线。",
            "branch_info": "翡翠个人线锁定节点（f323）。",
            "preset": {"hisui_regard": 3, "akiha_regard": 1, "flg6": 1},
        },
        {
            "id": "his_03", "cat": "hisui", "day": "DAY 07 · 深陷梦魇",
            "title": "难以醒来的幽闭病房", "sub": "DAY 07 · TRAPPED IN NIGHTMARE",
            "seen_label": "s399", "branch_label": "f399", "mode": "continue",
            "thumb": "images/cg/his_e04.webp", "cast": "远野志贵、翡翠",
            "desc": "身体日益衰弱、被困于暗黑噩梦中的志贵，逐渐发觉宅邸内的异样与自身记忆深处致命的违和感。",
            "branch_info": "翡翠线第七日节点（幽闭阶段开端）。",
            "preset": {"hisui_regard": 4, "akiha_regard": 1, "flg6": 1},
        },
        {
            "id": "his_04", "cat": "hisui", "day": "DAY 08 · 暗流",
            "title": "餐后红茶与崩溃的前奏", "sub": "DAY 08 · AFTERNOON TEA",
            "seen_label": "s402", "branch_label": "f402", "mode": "continue",
            "thumb": "images/cg/his_e08.webp", "cast": "远野志贵、翡翠、琥珀、远野秋叶",
            "desc": "客厅中看似平静的红茶时光背后，精神与肉体同步走向失控。双子侍女长达八年的命运轮盘开始加速旋转。",
            "branch_info": "翡翠线第八日长篇主线节点。",
            "preset": {"hisui_regard": 6, "akiha_regard": 1, "flg6": 1},
        },
        {
            "id": "his_05", "cat": "hisui", "day": "DAY 13 · 敲门声",
            "title": "终焉之门 · 真相大白", "sub": "DAY 13 · KNOCKING AT THE DOOR",
            "seen_label": "s408", "branch_label": "f408", "mode": "continue",
            "thumb": "images/cg/his_e06.webp", "cast": "远野志贵、翡翠、琥珀、远野四季",
            "desc": "咚、咚咚、咚。打破幽闭的敲门声响起，《月姬》全篇最具冲击力的双子互换真相与最终对决拉开帷幕。",
            "branch_info": "翡翠线最终章入口，直通 TRUE / GOOD 双结局。",
            "preset": {"hisui_regard": 7, "akiha_regard": 1, "flg6": 1},
        },
        {
            "id": "his_06", "cat": "hisui", "day": "EPILOGUE · TRUE END",
            "title": "翡翠 TRUE END · 真昼之月", "sub": "HISUI TRUE · MIDDAY MOON",
            "seen_label": "s412", "branch_label": "f412", "mode": "continue",
            "thumb": "images/cg/his_f03.webp", "cast": "远野志贵、翡翠、琥珀",
            "desc": "在所有谎言与复仇尘埃落定后，翡翠终于卸下八年的重担。这也是全作最深沉震撼、解开琥珀线前置锁的终局。",
            "branch_info": "翡翠线真结局（通关后解锁琥珀线入口，含完整终章与 ED）。",
            "preset": {"hisui_regard": 7, "akiha_regard": 1},
        },
        {
            "id": "his_07", "cat": "hisui", "day": "EPILOGUE · GOOD END",
            "title": "翡翠 GOOD END · 日向之梦", "sub": "HISUI GOOD · SUNNY DREAM",
            "seen_label": "s413", "branch_label": "f413", "mode": "continue",
            "thumb": "images/cg/his_e09.webp", "cast": "远野志贵、翡翠、琥珀",
            "desc": "千钧一发之际呼喊出那个名字，挽回了无法替代的羁绊。紧握翡翠的双手，无悔地向着微光继续前行。",
            "branch_info": "翡翠线好结局（含完整终章与 ED）。",
            "preset": {"hisui_regard": 7, "akiha_regard": 1},
        },

        # --- 里线 · 琥珀线 (KOHAKU ROUTE) ---
        {
            "id": "koh_01", "cat": "kohaku", "day": "DAY 05 · 琥珀线入口",
            "title": "假面后的微笑 · 琥珀个人线", "sub": "DAY 05 · BEHIND THE SMILE",
            "seen_label": "s324", "branch_label": "f324", "mode": "continue",
            "thumb": "images/cg/koha_e01a.webp", "cast": "远野志贵、琥珀",
            "desc": "通关翡翠线后方可踏入的隐藏终线。总是带着灿烂笑容操持宅邸的琥珀，内里却藏着无人触及的空洞与创伤。",
            "branch_info": "琥珀线正式分歧起点（f324 → f416）。",
            "preset": {"kohaku_regard": 4, "akiha_regard": 1, "flg6": 1},
        },
        {
            "id": "koh_02", "cat": "kohaku", "day": "DAY 05 · 异变初现",
            "title": "孤身惊醒与庭院丝带", "sub": "DAY 05 · AWAKENING ALONE",
            "seen_label": "s416", "branch_label": "f416", "mode": "continue",
            "thumb": "images/cg/koha_e03.webp", "cast": "远野志贵、琥珀",
            "desc": "背脊残留着被压迫般的剧痛独自醒来。在阳光洒落的日本庭院里，志贵一步步走近琥珀尘封的真实心声。",
            "branch_info": "琥珀线第五日主线节点。",
            "preset": {"kohaku_regard": 4, "akiha_regard": 1, "flg6": 1},
        },
        {
            "id": "koh_03", "cat": "kohaku", "day": "DAY 07 · 探寻真相",
            "title": "向琥珀询问 · 过去的钥匙", "sub": "DAY 07 · ASKING KOHAKU",
            "seen_label": "s417", "branch_label": "f417", "mode": "continue",
            "thumb": "images/cg/koha_e04.webp", "cast": "远野志贵、琥珀",
            "desc": "决定直接找琥珀问清宅邸隐藏的一切。微笑的人偶第一次露出了属于真正人类的颤抖与悲哀。",
            "branch_info": "琥珀线第七日主线。",
            "preset": {"kohaku_regard": 5, "akiha_regard": 1, "flg6": 1},
        },
        {
            "id": "koh_04", "cat": "kohaku", "day": "DAY 09 · 心跳声",
            "title": "暴走逼近与最后的守护", "sub": "DAY 09 · POUNDING HEART",
            "seen_label": "s422", "branch_label": "f422", "mode": "continue",
            "thumb": "images/cg/koha_e06.webp", "cast": "远野志贵、琥珀、远野秋叶",
            "desc": "沉重的心跳声回荡耳际，失控的狂血与远野家的最终清算已迫在眉睫。",
            "branch_info": "琥珀线第九日主线节点。",
            "preset": {"kohaku_regard": 5, "akiha_regard": 1, "flg6": 1},
        },
        {
            "id": "koh_05", "cat": "kohaku", "day": "DAY 11 · 决意",
            "title": "为了守护她的笑容", "sub": "DAY 11 · FOR HER SMILE",
            "seen_label": "s425", "branch_label": "f425", "mode": "continue",
            "thumb": "images/cg/koha_e08.webp", "cast": "远野志贵、琥珀、远野秋叶",
            "desc": "哪怕身体已达极限，志贵仍下定决心直面红赤化的秋叶，替一直独自承受地狱的琥珀斩断过往枷锁。",
            "branch_info": "琥珀线第十一日分支（含结局前关键选项）。",
            "preset": {"kohaku_regard": 5, "akiha_regard": 1, "flg6": 1},
        },
        {
            "id": "koh_06", "cat": "kohaku", "day": "EPILOGUE · TRUE END",
            "title": "琥珀 TRUE END · 向阳之庭", "sub": "KOHAKU TRUE · SUNNY GARDEN",
            "seen_label": "s429", "branch_label": "f429", "mode": "continue",
            "thumb": "images/cg/koha_f03.webp", "cast": "远野志贵、琥珀、翡翠、远野秋叶",
            "desc": "「欢迎回来。这次，就真的完成小时候的约定了。」全作五线最终的救赎，绽放在满园向阳花海之中。",
            "branch_info": "琥珀线唯一真结局（含完整终章与 ED）。",
            "preset": {"kohaku_regard": 5, "akiha_regard": 1},
        },

        # --- 知得留课堂与尾声月蚀 (DOJOS & ECLIPSE) ---
        {
            "id": "ext_01", "cat": "extra", "day": "知得留课堂 · 第 1 讲",
            "title": "动物乐园与首次 Dead End", "sub": "CIEL-SENSEI LESSON 01",
            "seen_label": "s511", "branch_label": "s511", "mode": "scene",
            "thumb": "images/bg/bg_06a.webp", "cast": "知得留老师、爱尔奎特",
            "desc": "欢迎来到《教教我吧！知得留老师！》第一回，为早早踏入 Dead End 的远野君送上无情吐槽与通关指南。",
            "branch_info": "独立道场小剧场（观看完毕返回标题菜单）。",
            "preset": {},
        },
        {
            "id": "ext_02", "cat": "extra", "day": "知得留课堂 · 第 2~4 讲",
            "title": "心惊胆战动物乐园连载篇", "sub": "CIEL-SENSEI · ANIMAL PARADISE",
            "seen_label": "s512", "branch_label": "s512", "mode": "scene",
            "thumb": "images/bg/bg_06a.webp", "cast": "知得留老师、爱尔奎特",
            "desc": "关于野生动物学与如何在尼禄·卡欧斯的兽群中活下来的爆笑吐槽课程。",
            "branch_info": "独立道场小剧场。",
            "preset": {},
        },
        {
            "id": "ext_03", "cat": "extra", "day": "知得留课堂 · 代班特辑",
            "title": "咖喱面包翘班事件", "sub": "CIEL-SENSEI · CURRY BREAK",
            "seen_label": "s515", "branch_label": "s515", "mode": "scene",
            "thumb": "images/bg/bg_06a.webp", "cast": "翡翠、爱尔奎特、远野志贵",
            "desc": "知得留老师跑去吃咖喱面包玩忽职守，由侍女翡翠临时主持的珍稀代班剧场！",
            "branch_info": "独立道场小剧场。",
            "preset": {},
        },
        {
            "id": "ext_04", "cat": "extra", "day": "知得留课堂 · 找人指南",
            "title": "左右不分与寻人基本法", "sub": "CIEL-SENSEI · FINDING ARCUEID",
            "seen_label": "s517", "branch_label": "s517", "mode": "scene",
            "thumb": "images/bg/bg_06a.webp", "cast": "知得留老师、爱尔奎特",
            "desc": "第六课：一针见血剖析远野君为什么总是在找人环节走错路。",
            "branch_info": "独立道场小剧场。",
            "preset": {},
        },
        {
            "id": "ext_05", "cat": "extra", "day": "知得留课堂 · 特别嘉宾",
            "title": "罗亚博士的吸血鬼讲座", "sub": "CIEL-SENSEI · DR. ROA",
            "seen_label": "s537", "branch_label": "s537", "mode": "scene",
            "thumb": "images/bg/bg_06a.webp", "cast": "知得留老师、罗阿博士",
            "desc": "请来反派 Boss 罗阿博士亲自客串点评如何与吸血鬼战斗的名场面道场。",
            "branch_info": "独立道场小剧场。",
            "preset": {},
        },
        {
            "id": "ext_06", "cat": "extra", "day": "知得留课堂 · 补习篇",
            "title": "课后强化补习（之一）", "sub": "CIEL-SENSEI · EXTRA LESSON I",
            "seen_label": "s543", "branch_label": "s543", "mode": "scene",
            "thumb": "images/bg/bg_06b.webp", "cast": "知得留老师、爱尔奎特",
            "desc": "琥珀线中面对无敌模式秋叶冲动出手的课后特别吐槽补习。",
            "branch_info": "独立道场小剧场。",
            "preset": {},
        },
        {
            "id": "ext_07", "cat": "extra", "day": "尾声 · 月蝕",
            "title": "「月蝕」ECLIPSE · 苍之魔法使的告别", "sub": "EPILOGUE · ECLIPSE",
            "seen_label": "eclipse", "branch_label": "eclipse", "mode": "scene",
            "thumb": "images/cg/ao_01.webp", "cast": "远野志贵、苍崎青子",
            "desc": "五线九结局全破后解锁的隐藏终章。在漫无边际的月夜草原上，少年与红发魔法使再度重逢，为整个《月姬》物语画下永恒句点。",
            "branch_info": "全结局达成后于标题画面与物语图谱同步开放。",
            "preset": {},
        },
    ]

    def get_flowchart_node(nid):
        for n in FLOWCHART_NODES:
            if n["id"] == nid:
                return n
        return FLOWCHART_NODES[0]

    def is_fc_node_available(node):
        """Multi-edition guard: ensure target labels exist in the user's imported script."""
        return bool(renpy.has_label(node["branch_label"]) and renpy.has_label(node["seen_label"]))

    def is_fc_node_unlocked(node):
        if not is_fc_node_available(node):
            return False
        if persistent.unlock_all_routes:
            return True
        if node["id"] == "com_00":
            return True
        if node["id"] == "ext_07":
            return is_tsukishoku_unlocked()
        if renpy.seen_label(node["seen_label"]):
            return True
        if node["branch_label"] and renpy.seen_label(node["branch_label"]):
            return True
        return False

    def get_fc_category_nodes(cat_id):
        if cat_id == "all":
            return FLOWCHART_NODES
        return [n for n in FLOWCHART_NODES if n["cat"] == cat_id]

    def get_fc_stats(cat_id):
        cn = get_fc_category_nodes(cat_id)
        cu = sum(1 for n in cn if is_fc_node_unlocked(n))
        au = sum(1 for n in FLOWCHART_NODES if is_fc_node_unlocked(n))
        at = len(FLOWCHART_NODES)
        cp = int(round(cu * 100.0 / len(cn))) if cn else 0
        ap = int(round(au * 100.0 / at)) if at else 0
        return cu, len(cn), cp, au, at, ap


default flowchart_target_node_id = "com_00"
default current_fc_node_id = None

init -1 python:
    # Live label -> Flowchart node tracker (saved in save files & synced with rollback!)
    FC_LABEL_TO_NODE = {}
    for _n in FLOWCHART_NODES:
        if _n.get("branch_label"):
            FC_LABEL_TO_NODE[_n["branch_label"]] = _n["id"]
        if _n.get("seen_label"):
            FC_LABEL_TO_NODE[_n["seen_label"]] = _n["id"]

    # Map secondary epilogue & post-ending Ciel-sensei dojo labels back to their parent ending node
    FC_LABEL_TO_NODE.update({
        "f52a": "arc_09", "s52": "arc_09", "f520": "arc_09", "s520": "arc_09",
        "f53a": "arc_10", "s53": "arc_10", "f521": "arc_10", "s521": "arc_10",
        "f527": "ciel_06", "s527": "ciel_06",
        "f526": "ciel_07", "s526": "ciel_07",
        "f541": "aki_08",  "s541": "aki_08",
        "f542": "aki_09",  "s542": "aki_09",
        "f530": "his_06",  "s530": "his_06",
        "f531": "his_07",  "s531": "his_07",
        "f545": "koh_06",  "s545": "koh_06",
    })

    def tsuki_format_save_name(node):
        if not node:
            return ""
        if is_ui_en():
            return node.get("sub", "")
        return f"{node['day']} · {node['title']}"

    def _tsuki_track_flowchart_label(name, abnormal):
        nid = FC_LABEL_TO_NODE.get(name)
        if nid:
            store.current_fc_node_id = nid
            store.save_name = tsuki_format_save_name(FC_NODE_MAP.get(nid))

    if _tsuki_track_flowchart_label not in config.label_callbacks:
        config.label_callbacks.append(_tsuki_track_flowchart_label)

    FC_VP_W = 1252
    FC_VP_H = 882
    FC_VP_W_MOBILE = 1784
    FC_VP_H_MOBILE = 840

    def fc_scroll_to_node(view_id, nid, compact_mobile=None):
        """Smoothly snap the Flowchart viewport vertically to center the target node."""
        if compact_mobile is None:
            compact_mobile = bool(renpy.variant("small"))
        vp_h = FC_VP_H_MOBILE if compact_mobile else FC_VP_H
        layout = get_fc_view_layout(view_id, compact_mobile=compact_mobile)
        canvas_h = layout["canvas_h"]
        vp = renpy.get_displayable("flowchart", "fc_vp")
        if vp is None:
            return
        max_scroll = max(0, canvas_h - vp_h)
        for _nid, _, _, ny, _, nh in layout["nodes"]:
            if _nid == nid:
                target_px = max(0, min(max_scroll, int(ny + nh // 2 - vp_h // 2)))
                # Update yadjustment.range BEFORE change() so cross-view jumps from shorter
                # views (e.g. 'extra' with range=0) are NEVER clamped by stale range values!
                vp.yadjustment.range = max_scroll
                vp.yadjustment.change(target_px)
                return

    def fc_scroll_to_top():
        vp = renpy.get_displayable("flowchart", "fc_vp")
        if vp is not None:
            vp.yadjustment.change(0)

    def get_fc_initial_yfrac(view_id, nid, compact_mobile=None):
        if compact_mobile is None:
            compact_mobile = bool(renpy.variant("small"))
        vp_h = FC_VP_H_MOBILE if compact_mobile else FC_VP_H
        layout = get_fc_view_layout(view_id, compact_mobile=compact_mobile)
        canvas_h = layout["canvas_h"]
        max_scroll = max(0, canvas_h - vp_h)
        if max_scroll <= 0:
            return 0.0
        for _nid, _, _, ny, _, nh in layout["nodes"]:
            if _nid == nid:
                target_px = max(0, min(max_scroll, int(ny + nh // 2 - vp_h // 2)))
                return float(target_px) / float(max_scroll)
        return 0.0

## ==============================================================================
## True Branch Continuation Dispatcher (Clears stale call stack + injects state!)
## ==============================================================================
label flowchart_jump_dispatcher:
    # CRITICAL: Wipe any stale in-game `call sXX` return frames so endings ALWAYS
    # return cleanly to Main Menu instead of popping back into an old Day 1 menu!
    $ renpy.set_return_stack([])
    $ renpy.block_rollback()
    $ quick_menu = True
    nvl clear
    stop music fadeout 1.0
    stop ambient fadeout 0.8
    $ tsuki_stop_sfx()
    $ tsuki_clear_stage()
    $ tsuki_reset_run_state()

    python:
        _fc_node = get_flowchart_node(flowchart_target_node_id)
        store.current_fc_node_id = _fc_node["id"]
        store.save_name = tsuki_format_save_name(_fc_node)
        for _vk, _vv in _fc_node.get("preset", {}).items():
            setattr(store, _vk, _vv)
        _fc_mode = _fc_node.get("mode", "continue")
        _fc_target = _fc_node["branch_label"]

    $ renpy.pause(0.35, hard=True)

    if _fc_mode == "continue":
        jump expression _fc_target
    else:
        call expression _fc_target
        nvl clear
        stop music fadeout 1.2
        stop ambient fadeout 0.8
        $ tsuki_stop_sfx()
        $ current_fc_node_id = None
        $ tsuki_solid("#000000", "crossfade_mid")
        $ renpy.pause(0.4, hard=True)
        $ renpy.set_return_stack([])
        return


init -1 python:
    # ==========================================================================
    # Frosted Mist Monochrome Chronological Tree Topology (5 Routes + Eclipse + 6 Dojos)
    # Compact 5 real route lanes (no empty Eclipse pseudo-column) with zero crossings.
    # ==========================================================================
    FC_VIEW_TABS = [
        ("all",   "全五线总览", "All Routes"),
        ("near",  "表线 · 近月", "Near Side"),
        ("far",   "里线 · 远月", "Far Side"),
        ("extra", "月蝕与课堂",  "Eclipse & Dojos"),
    ]

    # Master ALL-view (col, row) positions for main-route nodes across 5 real route columns:
    # col 0 = Arcueid, col 1 = Ciel | Near/Far seam | col 2 = Akiha, col 3 = Hisui, col 4 = Kohaku
    # ext_07 (Eclipse) sits centered on row 20; ext_01..ext_06 span row 21 evenly across all 5 lanes.
    FC_MASTER_POS = {
        # Prologue & Day 1 Common
        "com_00": (0, 0),
        "com_01": (0, 1),  "com_02": (1, 1),
        "com_03": (0, 2),
        "com_04": (0, 3),
        "com_05": (0, 4),  "aki_01": (2, 4),
        # Day 2 Near Side
        "com_06": (0, 5),
        "com_07": (0, 6),
        # Day 3 Near & Far
        "arc_01": (0, 7),  "aki_02": (2, 7),
        "arc_02": (0, 8),
        "arc_03": (0, 9),
        # Day 4 Branch Prep
        "arc_04": (0, 10), "aki_03": (2, 10), "his_01": (3, 10),
        # Day 5 Five-Route Split
        "arc_05": (0, 11), "ciel_01": (1, 11), "aki_04": (2, 11), "his_02": (3, 11), "koh_01": (4, 11),
        "koh_02": (4, 12),
        # Day 7
        "arc_06": (0, 13), "ciel_02": (1, 13), "his_03": (3, 13), "koh_03": (4, 13),
        # Day 8
        "aki_05": (2, 14), "his_04": (3, 14),
        # Day 9
        "arc_07": (0, 15), "ciel_03": (1, 15), "koh_04": (4, 15),
        # Day 10
        "ciel_04": (1, 16), "aki_06": (2, 16),
        # Day 11-13 Climax
        "arc_08": (0, 17), "ciel_05": (1, 17), "aki_07": (2, 17), "his_05": (3, 17), "koh_05": (4, 17),
        # Epilogue: 5 TRUE ENDS
        "arc_09": (0, 18), "ciel_06": (1, 18), "aki_08": (2, 18), "his_06": (3, 18), "koh_06": (4, 18),
        # Epilogue: 4 GOOD / NORMAL ENDS
        "arc_10": (0, 19), "ciel_07": (1, 19), "aki_09": (2, 19), "his_07": (3, 19),
    }

    FC_DOJO_IDS = ("ext_01", "ext_02", "ext_03", "ext_04", "ext_05", "ext_06")

    # Concise single-line chapter captions rendered along the bottom scrim of each node tile
    FC_SHORT_LABELS = {
        "com_00":  ("割草之夏",   "Blue Glasses"),
        "com_01":  ("教室晨谈",   "Classroom"),
        "com_02":  ("中庭邂逅",   "Courtyard"),
        "com_03":  ("夕阳十字路", "Crossroads"),
        "com_04":  ("远野宅邸",   "Tohno Manor"),
        "com_05":  ("深夜分水岭", "Midnight Gate"),
        "com_06":  ("直死之梦",   "Death Eyes"),
        "com_07":  ("十七分割",   "17 Pieces"),
        "arc_01":  ("不死真祖",   "Resurrection"),
        "arc_02":  ("血之誓约",   "Guardian Pact"),
        "arc_03":  ("混沌死斗",   "Vs. Chaos"),
        "arc_04":  ("纯白房间",   "White Room"),
        "arc_05":  ("晨光搜查",   "Morning Light"),
        "arc_06":  ("回忆之庭",   "Old Garden"),
        "arc_07":  ("纯白之伤",   "Eve of Fate"),
        "arc_08":  ("罗阿决战",   "Final Night"),
        "arc_09":  ("月姬",       "Moon Princess"),
        "arc_10":  ("黎明之月",   "Dawn Moon"),
        "ciel_01": ("代行暗面",   "Executor"),
        "ciel_02": ("灼热之雨",   "Scorching Rain"),
        "ciel_03": ("第七圣典",   "7th Scripture"),
        "ciel_04": ("暴走与救赎", "Erosion"),
        "ciel_05": ("校舍终局",   "Final Trial"),
        "ciel_06": ("日光",       "Sunlight"),
        "ciel_07": ("白昼之梦",   "Daydream"),
        "aki_01":  ("远野深渊",   "Far Side"),
        "aki_02":  ("盛夏幻影",   "Summer Mirage"),
        "aki_03":  ("茜之兆",     "Crimson Omen"),
        "aki_04":  ("红发当家",   "Tohno Blood"),
        "aki_05":  ("炽热一夜",   "Vermilion"),
        "aki_06":  ("庭院丝带",   "Garden Ribbon"),
        "aki_07":  ("朱红终夜",   "Final Choice"),
        "aki_08":  ("苍之月",     "Blue Moon"),
        "aki_09":  ("远方的苇莺", "Warbler"),
        "his_01":  ("沉寂侍女",   "Silent Maid"),
        "his_02":  ("微醺之夜",   "Banquet"),
        "his_03":  ("幽闭梦魇",   "Nightmare"),
        "his_04":  ("餐后红茶",   "Afternoon Tea"),
        "his_05":  ("真相破晓",   "At the Door"),
        "his_06":  ("真昼之月",   "Midday Moon"),
        "his_07":  ("日向之梦",   "Sunny Dream"),
        "koh_01":  ("假面微笑",   "Behind Smile"),
        "koh_02":  ("孤身惊醒",   "Awakening"),
        "koh_03":  ("过去钥匙",   "Asking Kohaku"),
        "koh_04":  ("心跳暴走",   "Pounding Heart"),
        "koh_05":  ("樱花之夜",   "For Her Smile"),
        "koh_06":  ("向阳之庭",   "Sunny Garden"),
        "ext_01":  ("第1讲",      "Lesson 01"),
        "ext_02":  ("第2讲",      "Lesson 02"),
        "ext_03":  ("代班篇",     "Substitute"),
        "ext_04":  ("第6讲",      "Lesson 06"),
        "ext_05":  ("罗阿篇",     "Dr. Roa"),
        "ext_06":  ("补习篇",     "Extra Class"),
        "ext_07":  ("月蝕 · ECLIPSE", "ECLIPSE"),
    }

    # Right-aligned Day Divider Bands (row -> list of day titles shown on left)
    FC_MASTER_DAYS = {
        0:  ["0／割草之夏", "序章"],
        1:  ["1／翻转的日常", "远野宅邸"],
        5:  ["2／直死之眼", "十七分割"],
        7:  ["3／真祖与混沌", "盛夏幻影"],
        10: ["4／同行与茜兆"],
        11: ["5／五线分歧"],
        13: ["7／回忆与梦魇"],
        14: ["8／红发与暗流"],
        15: ["9／纯白之伤", "第七圣典"],
        16: ["10／庭院丝带"],
        17: ["11-13／最终夜"],
        18: ["终／五线结局"],
        20: ["月蝕／ECLIPSE"],
        21: ["番外／知得留"],
    }

    FC_MASTER_DAYS_EN = {
        0:  ["0 / Prologue", "Blue Glasses"],
        1:  ["1 / Tohno Mansion", "First Day"],
        5:  ["2 / Death Eyes", "17 Pieces"],
        7:  ["3 / Chaos & Mirage", "Resurrection"],
        10: ["4 / White Room", "Crimson Omen"],
        11: ["5 / Five-Route Split"],
        13: ["7 / Old Garden", "Nightmare"],
        14: ["8 / Vermilion", "Afternoon Tea"],
        15: ["9 / Eve of Fate", "7th Scripture"],
        16: ["10 / Ribbon & Erosion"],
        17: ["11-13 / Final Night"],
        18: ["End / Five Routes"],
        20: ["ECLIPSE / Epilogue"],
        21: ["Extra / Ciel-Sensei"],
    }

    FC_CAST_EN = {
        "远野志贵": "Shiki Tohno",
        "苍崎青子": "Aoko Aozaki",
        "乾有彦": "Arihiko Inui",
        "希耶尔": "Ciel",
        "弓塚五月": "Satsuki Yumizuka",
        "翡翠": "Hisui",
        "琥珀": "Kohaku",
        "远野秋叶": "Akiha Tohno",
        "爱尔奎特": "Arcueid",
        "尼禄·卡欧斯": "Nrvnqsr Chaos",
        "罗阿": "Roa",
        "远野四季": "SHIKI Tohno",
        "知得留老师": "Ciel-Sensei",
        "罗阿博士": "Dr. Roa",
    }

    def fc_translate_cast(cast_zh):
        parts = [p.strip() for p in cast_zh.split("、") if p.strip()]
        return ", ".join(FC_CAST_EN.get(p, p) for p in parts)

    def fc_short_label(nid):
        zh, en = FC_SHORT_LABELS.get(nid, ("", ""))
        return en if is_ui_en() else zh

    FC_EN_DETAILS = {
        "com_00": (
            "PROLOGUE · BLUE GLASSES",
            "The Blue Glasses",
            "After an accident eight years ago, Shiki began seeing black lines of death across all things. On a late-summer hillside, the red-haired mage Aoko Aozaki grants him glasses that seal his eyes—and a promise to live.",
            "Story opening · Leads directly into Day 1 morning split (Classroom / Courtyard).",
        ),
        "com_01": (
            "DAY 01 · CLASSROOM",
            "Classroom Morning",
            "Shiki arrives early at school to chat with his close friend Arihiko Inui. After eight years living with the Arima family, word arrives summoning him back to the Tohno mansion.",
            "Akiha-leaning morning branch · Lunchtime opens Cafeteria or Hallway choices.",
        ),
        "com_02": (
            "DAY 01 · COURTYARD",
            "Courtyard Encounter",
            "Drawn by a rhythmic hammering sound along the tree-lined walkway, Shiki meets third-year senior Ciel crouched beside a broken flowerbed trellis.",
            "Key Ciel affection starting point · Unlocks later Tea Ceremony Room meetings.",
        ),
        "com_03": (
            "DAY 01 · WAY HOME",
            "Sunset Intersection",
            "Leaving the school gates at dusk, Shiki runs into classmate Satsuki Yumizuka at the sunset crossroads before heading up the hill toward the Tohno estate.",
            "Sets Satsuki foreshadowing flag and leads to the Tohno Mansion front gate.",
        ),
        "com_04": (
            "DAY 01 · TOHNO MANSION",
            "Tohno Mansion",
            "Climbing the hill to the austere western-style estate, Shiki reunites with his sister Akiha—now head of the house—and twin maids Hisui and Kohaku.",
            "Start of the Mansion arc · Evening actions lead to the Near / Far Side split.",
        ),
        "com_05": (
            "DAY 01 · MIDNIGHT GATE",
            "Near / Far Side Gate",
            "On his first night in the mansion, strange barking and commotion stir outside the window. Stepping out to check or staying inside splits fate between the Near Side and Far Side.",
            "Core route divergence · Going outside leads to Arcueid; staying inside leads to Far Side (unlocked after clearing a Near Side route).",
        ),
        "com_06": (
            "DAY 02 · NEAR SIDE",
            "Eyes of Death Perception",
            "Dreams recall Sensei's warning about the lines of death. Beneath an ordinary second day of school, a fateful encounter quietly approaches.",
            "Day 2 Near Side entry · Leads to the downtown incident after fifth period (preserves Arcueid / Ciel flags).",
        ),
        "com_07": (
            "DAY 02 · 17 PIECES",
            "Seventeen Pieces",
            "A crow lands outside the fifth-period classroom window. Leaving early into the shopping district, Shiki passes a blonde woman in white—and an overwhelming impulse consumes him.",
            "Key Day 2 Near Side turning point; leads into Day 3.",
        ),
        "arc_01": (
            "DAY 03 · ARCUEID ROUTE",
            "Resurrection",
            "Waking from a feverish, blood-stained nightmare, the rain has stopped. Along the avenue into town, the very woman he cut apart walks toward him with a bright smile.",
            "Arcueid Route Day 3 spine · The True Ancestor's demand and the bodyguard pact.",
        ),
        "arc_02": (
            "DAY 03 · GUARDIAN PACT",
            "Guardian Pact",
            "A promise once made cannot be abandoned. Shiki watches over the pale, sleeping Arcueid as Nrvnqsr Chaos's beasts encircle the hotel under cover of night.",
            "Day 3 hotel branch · Choosing to return home triggers a Bad End.",
        ),
        "arc_03": (
            "DAY 03 · AGAINST CHAOS",
            "Against Chaos",
            "Recalling Aoko's words, Shiki casts aside hesitation and stands beside Arcueid to confront the Dead Apostle Nrvnqsr Chaos and his 666 beasts.",
            "Day 3 confrontation with Nrvnqsr Chaos.",
        ),
        "arc_04": (
            "DAY 04 · THE WHITE ROOM",
            "The White Room",
            "Waking at dawn in Arcueid's hotel room, the two join forces to track the 'Serpent' hiding in Misaki Town—the endlessly reincarnating vampire Roa.",
            "Post-hotel continuation · Leads to Arcueid Day 5 (prior Day 3 street encounter with Ciel diverges into Ciel Route).",
        ),
        "arc_05": (
            "DAY 05 · MORNING LIGHT",
            "Morning Light",
            "Waking to crisp sunlight back at the Tohno mansion, Shiki sets out into town as Arcueid's secret and Roa's trail begin to converge.",
            "Arcueid Route Day 5 main branch.",
        ),
        "arc_06": (
            "DAY 07 · FORGOTTEN GARDEN",
            "Forgotten Garden",
            "Fragments of a vast childhood mansion drift through a dream. On Day 7, Arcueid's suppressed bloodlust collides head-on with their growing bond.",
            "Arcueid Route Day 7 main branch.",
        ),
        "arc_07": (
            "DAY 09 · EVE OF FATE",
            "Eve of Fate",
            "Morning breeze and birdsong drift through the open window as Roa's true identity and the truth Arcueid has hidden close in.",
            "Key bridge into the schoolhouse confrontation and final night.",
        ),
        "arc_08": (
            "DAY 11 · FINAL NIGHT",
            "Final Confrontation",
            "Roused by Hisui on the final day, every thread of fate and death converges on the moonlit schoolhouse.",
            "Arcueid Route final day; leads directly to the True / Good ending split.",
        ),
        "arc_09": (
            "EPILOGUE · TRUE END",
            "Arcueid True · Moon Princess",
            "With Roa defeated and late autumn drawing to a close, Shiki keeps his promise in the crimson twilight classroom, gazing at the unfading pale moon until dawn.",
            "Arcueid Route True Ending (includes prelude, epilogue, and credits).",
        ),
        "arc_10": (
            "EPILOGUE · GOOD END",
            "Arcueid Good · Dawn Moon",
            "Unable to forget the blonde girl's promise, the two overcome the fate of eternal slumber and step forward hand in hand beneath a cloudless morning sky.",
            "Arcueid Route Good Ending (includes prelude, epilogue, and credits).",
        ),
        "ciel_01": (
            "DAY 05 · CIEL ROUTE",
            "Executor of the Church",
            "Entering Ciel's route proper, Shiki glimpses the heavy truth concealed behind his gentle upperclassman: an Executor of the Holy Church's Burial Agency.",
            "Official Day 5 Ciel Route branch entry.",
        ),
        "ciel_02": (
            "DAY 07 · SCORCHING RAIN",
            "Scorching Rain",
            "Feverish dreams of scorching rain and tangled emotions rise to the surface as the rivalry between Ciel and Arcueid sharpens and Ciel confesses her past.",
            "Ciel Route Day 7 main branch.",
        ),
        "ciel_03": (
            "DAY 09 · 7TH SCRIPTURE",
            "Eight Years in Shadow",
            "Roa's dormant soul—hidden in the dark for eight years—begins eroding Shiki's mind. Ciel raises the Seventh Holy Scripture to sever the cycle of reincarnation.",
            "Ciel Route Day 9 main branch.",
        ),
        "ciel_04": (
            "DAY 10 · EROSION",
            "Erosion of Sanity",
            "Jolting awake like a wound-up doll, Shiki fights against Roa's surging persona as the three-way clash across school and night streets reaches breaking point.",
            "Ciel Route Day 10 leading straight into the final day.",
        ),
        "ciel_05": (
            "DAY 12 · FINAL JUDGMENT",
            "Final Judgment",
            "Ciel vanishes without farewell, leaving an empty room behind. Determined to end the tragedy, Shiki races toward the site of the final reckoning.",
            "Ciel Route final day · Leads to True or Good Ending based on affection and choices.",
        ),
        "ciel_06": (
            "EPILOGUE · TRUE END",
            "Ciel True · Sunlight",
            "Freed at last from curses and endless night, the two step out into warm, long-awaited sunlight to face a tomorrow that truly belongs to them.",
            "Ciel Route True Ending (complete epilogue and credits).",
        ),
        "ciel_07": (
            "EPILOGUE · GOOD END",
            "Ciel Good · Daydream",
            "A miraculous compromise where neither side yields. Both upperclassman and vampire princess pull Shiki into lively, chaotic, and unexpectedly warm days.",
            "Ciel Route Good Ending (complete epilogue and credits).",
        ),
        "aki_01": (
            "DAY 01 · FAR SIDE",
            "Sleepless Night",
            "Choosing to stay in bed and ignore the howling outside, Shiki never meets the True Ancestor—and instead steps into the eight-year secrets of the Tohno bloodline.",
            "Far Side opening chapter (Akiha-leaning baseline).",
        ),
        "aki_02": (
            "DAY 03 · SUMMER MIRAGE",
            "Summer Mirage",
            "Memories of a scorching childhood summer flicker back as an unnatural vampiric threat closes in on classmate Satsuki Yumizuka.",
            "Far Side Day 3 spine · Satsuki branch and mansion events unfold.",
        ),
        "aki_03": (
            "DAY 04 · CRIMSON OMEN",
            "Crimson Omen",
            "Waking in harsh daylight, Shiki senses the cursed crimson price hidden beneath his composed, strict sister Akiha's bearing as head of the Tohno family.",
            "Akiha Route Day 4 main branch.",
        ),
        "aki_04": (
            "DAY 05 · AKIHA ROUTE",
            "Blood of Tohno",
            "Awakening to searing pain at dawn, Shiki locks onto Akiha's route as an eight-year sibling bond confronts the Tohno family's inversion impulse.",
            "Official Akiha Route lock-in chapter.",
        ),
        "aki_05": (
            "DAY 08 · VERMILION TRUTH",
            "Vermilion Truth",
            "Through worsening anemia and restless nights, Shiki edges closer to the truth of Akiha's 'Origami' power and the life they silently share.",
            "Akiha Route Day 8 main branch.",
        ),
        "aki_06": (
            "DAY 10 · GARDEN RIBBON",
            "Ribbon in the Garden",
            "In an empty garden, memories of a weeping child surface. The stolen identity, the demon blood, and the truth of the underground cell come into full view.",
            "Akiha Route Day 10 main branch.",
        ),
        "aki_07": (
            "DAY 12 · FINAL NIGHT",
            "Someone Else's Dream",
            "Glimpsing SHIKI Tohno's cruel past in a dream, Shiki must make a devastating yet gentle choice before Akiha's crimson inversion consumes her completely.",
            "Akiha Route final day entry · Leads to True or Normal Ending.",
        ),
        "aki_08": (
            "EPILOGUE · TRUE END",
            "Akiha True · Blue Moon",
            "Death is never salvation. After returning half of his life to his sister, Akiha waits alone before the hillside mansion, certain her brother will someday return.",
            "Akiha Route True Ending (complete epilogue and credits).",
        ),
        "aki_09": (
            "EPILOGUE · NORMAL END",
            "Akiha Normal · Distant Warbler",
            "Holding on to the hope of greeting Akiha with an ordinary 'Hey' the day she opens her eyes again, Shiki chooses to keep living forward.",
            "Akiha Route Normal Ending (complete epilogue, credits, and Ciel-Sensei lesson).",
        ),
        "his_01": (
            "DAY 04 · HISUI ROUTE",
            "Silent Maid",
            "Pushing open the heavy iron gate back to the estate, Shiki notices an unspoken weight behind his meticulous, soft-spoken maid Hisui's gaze.",
            "Hisui Route Day 4 branch.",
        ),
        "his_02": (
            "DAY 05 · BANQUET",
            "Mansion Banquet",
            "A welcome dinner in the parlor turns into a lively drinking party where Hisui briefly drops her guarded composure, locking in her personal route.",
            "Official Hisui Route lock-in chapter.",
        ),
        "his_03": (
            "DAY 07 · NIGHTMARE",
            "Trapped in Nightmare",
            "Growing weaker by the day inside a darkened sickroom, Shiki senses something terribly wrong within both the mansion and his own memories.",
            "Hisui Route Day 7 branch (start of the confinement section).",
        ),
        "his_04": (
            "DAY 08 · AFTERNOON TEA",
            "Afternoon Tea",
            "Beneath a calm afternoon tea in the parlor, mind and body begin to fracture as the twin maids' eight-year wheel of fate accelerates.",
            "Hisui Route Day 8 extended main chapter.",
        ),
        "his_05": (
            "DAY 13 · AT THE DOOR",
            "Knocking at the Door",
            "Knock, knock-knock, knock. The sound shatters the silence of confinement, unveiling the twin-switch secret and the final confrontation.",
            "Hisui Route finale entry · Leads to True or Good Ending.",
        ),
        "his_06": (
            "EPILOGUE · TRUE END",
            "Hisui True · Midday Moon",
            "When every lie and vendetta falls quiet, Hisui finally lays down an eight-year burden. Clearing this ending permanently unlocks Kohaku's route.",
            "Hisui Route True Ending (unlocks Kohaku Route entry; complete epilogue and credits).",
        ),
        "his_07": (
            "EPILOGUE · GOOD END",
            "Hisui Good · Sunny Dream",
            "Calling out that one irreplaceable name at the final instant saves a fragile bond. Taking Hisui's hand, Shiki steps forward toward a quiet dawn.",
            "Hisui Route Good Ending (complete epilogue and credits).",
        ),
        "koh_01": (
            "DAY 05 · KOHAKU ROUTE",
            "Behind the Smile",
            "The hidden final route unlocked after clearing Hisui's story. Behind Kohaku's effortless, radiant smile lies an untouched emptiness and ancient scar.",
            "Official Kohaku Route divergence point.",
        ),
        "koh_02": (
            "DAY 05 · AWAKENING",
            "Awakening Alone",
            "Waking alone with a crushing ache in his back, Shiki steps into the sunlit Japanese garden and begins reaching toward Kohaku's buried true voice.",
            "Kohaku Route Day 5 main branch.",
        ),
        "koh_03": (
            "DAY 07 · ASKING KOHAKU",
            "Asking Kohaku",
            "Resolving to question Kohaku directly about the estate's secrets, Shiki sees the smiling doll tremble for the first time with unmistakably human grief.",
            "Kohaku Route Day 7 main branch.",
        ),
        "koh_04": (
            "DAY 09 · POUNDING HEART",
            "Pounding Heart",
            "A heavy heartbeat pounds in Shiki's ears as runaway crimson blood and the final reckoning of the Tohno household draw near.",
            "Kohaku Route Day 9 main branch.",
        ),
        "koh_05": (
            "DAY 11 · FOR HER SMILE",
            "For Her Smile",
            "Even pushed past his physical limit, Shiki resolves to face crimson Akiha and sever the past that kept Kohaku trapped in silent hell.",
            "Kohaku Route Day 11 branch (contains a critical pre-ending choice).",
        ),
        "koh_06": (
            "EPILOGUE · TRUE END",
            "Kohaku True · Sunny Garden",
            "'Welcome home. This time, let's really keep our childhood promise.' The final redemption of all five routes blooms across a sunlit garden.",
            "Kohaku Route sole True Ending (complete epilogue and credits).",
        ),
        "ext_01": (
            "CIEL-SENSEI · LESSON 01",
            "Ciel-Sensei Lesson 01",
            "Welcome to 'Teach Me, Ciel-Sensei!' Lesson 1—delivering merciless commentary and survival tips for reaching your very first Dead End.",
            "Standalone dojo skit (returns to Main Menu when finished).",
        ),
        "ext_02": (
            "CIEL-SENSEI · LESSONS 2–4",
            "Animal Paradise Series",
            "A rapid-fire comedy lecture on wildlife safety and how not to get mauled by Nrvnqsr Chaos's menagerie.",
            "Standalone dojo skit.",
        ),
        "ext_03": (
            "CIEL-SENSEI · SUBSTITUTE",
            "Curry Bread Truancy",
            "Ciel-Sensei sneaks off for curry bread, leaving maid Hisui to host an ultra-rare substitute Dead End classroom!",
            "Standalone dojo skit.",
        ),
        "ext_04": (
            "CIEL-SENSEI · LESSON 06",
            "Finding Arcueid 101",
            "Lesson 6: a sharp breakdown of why Tohno-kun keeps taking the wrong turn whenever he goes looking for someone.",
            "Standalone dojo skit.",
        ),
        "ext_05": (
            "CIEL-SENSEI · GUEST LECTURE",
            "Dr. Roa's Vampire Seminar",
            "Arch-villain Dr. Roa drops in as a special guest to critique Shiki's vampire-fighting form firsthand.",
            "Standalone dojo skit.",
        ),
        "ext_06": (
            "CIEL-SENSEI · EXTRA CLASS",
            "Remedial Review I",
            "After-school remedial commentary for charging recklessly at invincible Akiha during Kohaku's route.",
            "Standalone dojo skit.",
        ),
        "ext_07": (
            "EPILOGUE · ECLIPSE",
            "ECLIPSE · Farewell to the Blue",
            "Hidden grand epilogue unlocked after clearing all nine endings across five routes. On a boundless moonlit meadow, the boy and the red-haired mage meet once more.",
            "Unlocked on both Title Screen and Flowchart once all 9 endings are cleared.",
        ),
    }

    _EN_MINOR_WORDS = {"a", "an", "and", "at", "by", "for", "from", "in", "of", "on", "or", "the", "to", "with"}

    def _fc_smart_title(s):
        words = s.lower().split()
        out = []
        for idx, w in enumerate(words):
            if idx > 0 and w in _EN_MINOR_WORDS:
                out.append(w)
            elif "'" in w:
                head, tail = w.split("'", 1)
                out.append(head.capitalize() + "'" + tail)
            else:
                out.append(w.capitalize())
        return " ".join(out)

    def fc_en_detail_fields(node):
        """Return clean English (day_tag, eyebrow_sub, title, desc, branch_info) for the detail panel."""
        nid = node["id"]
        sub = node.get("sub", "")
        meta = FC_EN_DETAILS.get(nid)
        if meta:
            day_tag, title_en, desc_en, branch_en = meta
            return day_tag, sub, title_en, desc_en, branch_en
        if "·" in sub:
            left, right = [p.strip() for p in sub.split("·", 1)]
            return left, sub, _fc_smart_title(right), "", ""
        return "EXTRA · DOJO", sub, _fc_smart_title(sub), "", ""

    # Directed parent -> child edges (mode: "split" bends right after parent, "merge" bends right above child)
    FC_MASTER_EDGES = [
        ("com_00", "com_01", "split"),
        ("com_00", "com_02", "split"),
        ("com_01", "com_03", "merge"),
        ("com_02", "com_03", "merge"),
        ("com_03", "com_04", "split"),
        ("com_04", "com_05", "split"),
        # Day 1 Night Near / Far Split
        ("com_05", "com_06", "split"),
        ("com_05", "aki_01", "horiz"),
        # Near Side Spine
        ("com_06", "com_07", "split"),
        ("com_07", "arc_01", "split"),
        ("arc_01", "arc_02", "split"),
        ("arc_02", "arc_03", "split"),
        ("arc_03", "arc_04", "split"),
        # Arcueid & Ciel Route Split
        ("arc_04", "arc_05", "split"),
        ("arc_04", "ciel_01", "split"),
        ("arc_05", "arc_06", "split"),
        ("arc_06", "arc_07", "split"),
        ("arc_07", "arc_08", "split"),
        ("arc_08", "arc_09", "split"),
        ("arc_08", "arc_10", "fork_side"),
        ("ciel_01", "ciel_02", "split"),
        ("ciel_02", "ciel_03", "split"),
        ("ciel_03", "ciel_04", "split"),
        ("ciel_04", "ciel_05", "split"),
        ("ciel_05", "ciel_06", "split"),
        ("ciel_05", "ciel_07", "fork_side"),
        # Far Side Spine (Akiha / Hisui / Kohaku)
        ("aki_01", "aki_02", "split"),
        ("aki_02", "aki_03", "merge"),
        ("aki_02", "his_01", "merge"),
        ("aki_03", "aki_04", "split"),
        ("aki_04", "aki_05", "split"),
        ("aki_05", "aki_06", "split"),
        ("aki_06", "aki_07", "split"),
        ("aki_07", "aki_08", "split"),
        ("aki_07", "aki_09", "fork_side"),
        ("his_01", "his_02", "split"),
        ("his_01", "koh_01", "split"),
        ("his_02", "his_03", "split"),
        ("his_03", "his_04", "split"),
        ("his_04", "his_05", "split"),
        ("his_05", "his_06", "split"),
        ("his_05", "his_07", "fork_side"),
        ("koh_01", "koh_02", "split"),
        ("koh_02", "koh_03", "split"),
        ("koh_03", "koh_04", "split"),
        ("koh_04", "koh_05", "split"),
        ("koh_05", "koh_06", "split"),
        # All 5 Routes (both TRUE and GOOD/NORMAL endings) converge into Grand Finale 「月蝕」ECLIPSE
        ("arc_09", "ext_07", "eclipse_side"),
        ("arc_10", "ext_07", "eclipse"),
        ("ciel_06", "ext_07", "eclipse_side"),
        ("ciel_07", "ext_07", "eclipse"),
        ("aki_08", "ext_07", "eclipse_side"),
        ("aki_09", "ext_07", "eclipse"),
        ("his_06", "ext_07", "eclipse_side"),
        ("his_07", "ext_07", "eclipse"),
        ("koh_06", "ext_07", "eclipse"),
    ]

    # Restrained monochrome top-right ending badges (Dojos use their bottom caption directly)
    FC_ENDING_BADGES = {
        "arc_09": "TRUE", "arc_10": "GOOD",
        "ciel_06": "TRUE", "ciel_07": "GOOD",
        "aki_08": "TRUE", "aki_09": "NORMAL",
        "his_06": "TRUE", "his_07": "GOOD",
        "koh_06": "TRUE",
        "ext_07": "ECLIPSE",
    }

    FC_NODE_MAP = {n["id"]: n for n in FLOWCHART_NODES}

    # Subtle desaturation & darkening for unselected unlocked tiles so they settle into frosted glass
    FC_IDLE_MATRIX = SaturationMatrix(0.62) * BrightnessMatrix(-0.12)

    # Pre-built shared Frame displayables & per-(thumb, size, state) caches to eliminate per-frame churn
    FC_MASK_RR10 = Frame("gui/mist/mask_rr10.png", 14, 14)
    FC_MASK_RR12 = Frame("gui/mist/mask_rr12.png", 16, 16)
    FC_NODE_LOCKED_FRAME = Frame("gui/mist/fc_node_locked.png", 14, 14)
    FC_RIM_IDLE = Frame("gui/mist/fc_node_rim_idle.png", 14, 14)
    FC_RIM_HERE = Frame("gui/mist/fc_node_rim_here.png", 14, 14)
    FC_RIM_HOVER = Frame("gui/mist/fc_node_rim_hover.png", 14, 14)
    FC_RIM_SEL = Frame("gui/mist/fc_node_rim_sel.png", 14, 14)
    FC_BADGE_FRAME = Frame("gui/mist/fc_badge_bg.png", 8, 8)
    FC_META_BOX_FRAME = Frame("gui/mist/fc_meta_box.png", 16, 16)
    FC_MOBILE_SHEET_FRAME = Frame(Transform("gui/mist/modal.png", alpha=0.84), 28, 28)

    _FC_NODE_BG_CACHE = {}
    _FC_PREVIEW_BG_CACHE = {}

    def fc_resolve_thumb_path(thumb):
        """Prefer pre-generated 320x240 WebP thumbnails (mobile pack) with full-image fallback."""
        if thumb.startswith("images/bg/"):
            cand = "images/thumbs/bg/" + thumb[len("images/bg/"):]
            if renpy.loadable(cand):
                return cand
        elif thumb.startswith("images/cg/"):
            cand = "images/thumbs/cg/" + thumb[len("images/cg/"):]
            if renpy.loadable(cand):
                return cand
        return thumb

    def fc_make_node_bg(node, nw, nh, bright=False):
        """Return cached 10px rounded-corner scene thumbnail + bottom dark scrim for a flowchart node."""
        thumb = fc_resolve_thumb_path(node["thumb"])
        loadable = bool(renpy.loadable(thumb))
        key = (thumb, loadable, nw, nh, bool(bright))
        cached = _FC_NODE_BG_CACHE.get(key)
        if cached is not None:
            return cached

        if loadable:
            aspect = float(nw) / float(max(1, nh))
            crop_h = min(1.0, (4.0 / 3.0) / aspect)
            crop_y = min(0.06, max(0.0, (1.0 - crop_h) * 0.25))
            if bright:
                img = Transform(thumb, crop=(0.0, crop_y, 1.0, crop_h), crop_relative=True, xysize=(nw, nh))
            else:
                img = Transform(
                    thumb,
                    crop=(0.0, crop_y, 1.0, crop_h),
                    crop_relative=True,
                    xysize=(nw, nh),
                    matrixcolor=FC_IDLE_MATRIX,
                )
        else:
            img = Solid("#121a28", xsize=nw, ysize=nh)

        comp = Composite(
            (nw, nh),
            (0, 0), img,
            (0, 0), Transform("gui/mist/fc_thumb_grad.png", xysize=(nw, nh)),
        )
        disp = AlphaMask(comp, FC_MASK_RR10)
        _FC_NODE_BG_CACHE[key] = disp
        return disp

    def fc_make_preview_bg(node, pw, ph):
        """Return cached 12px rounded-corner hero preview artwork + bottom dark scrim for the detail card."""
        thumb = node["thumb"]
        loadable = bool(renpy.loadable(thumb))
        key = (thumb, loadable, pw, ph)
        cached = _FC_PREVIEW_BG_CACHE.get(key)
        if cached is not None:
            return cached

        if loadable:
            aspect = float(pw) / float(max(1, ph))
            crop_h = min(1.0, (4.0 / 3.0) / aspect)
            crop_y = min(0.05, max(0.0, (1.0 - crop_h) * 0.25))
            img = Transform(thumb, crop=(0.0, crop_y, 1.0, crop_h), crop_relative=True, xysize=(pw, ph))
        else:
            img = Solid("#121a28", xsize=pw, ysize=ph)

        comp = Composite(
            (pw, ph),
            (0, 0), img,
            (0, 0), Transform("gui/mist/fc_preview_grad.png", xysize=(pw, ph)),
        )
        disp = AlphaMask(comp, FC_MASK_RR12)
        _FC_PREVIEW_BG_CACHE[key] = disp
        return disp

    def get_fc_view_layout(view_id, compact_mobile=False):
        """
        Compute pixel-exact node rectangles, sticky lane header centers, day divider bands,
        and monochrome orthogonal connector segments for ('all', 'near', 'far', 'extra').
        When compact_mobile=True (small phone screens), uses the full 1764px canvas width
        with larger touch-friendly tiles while the detail card opens as an overlay drawer.
        """
        canvas_w = 1764 if compact_mobile else 1238
        day_right_x = 274 if compact_mobile else 196
        area_center = 1006 if compact_mobile else 722
        master_days = FC_MASTER_DAYS_EN if is_ui_en() else FC_MASTER_DAYS

        rect_map = {}
        nodes_out = []
        day_bands = []
        lane_headers = []
        divider_x = None
        divider_y_end = 0
        eclipse_bus_y = None

        if view_id == "all":
            if compact_mobile:
                tree_y0 = 32
                row_pitch = 168
                tile_w, tile_h = 236, 126
                col_xs = [318, 586, 892, 1160, 1428]
                divider_x = 856
            else:
                tree_y0 = 26
                row_pitch = 122
                tile_w, tile_h = 154, 88
                # 5 compact real route lanes centered across [226, 1218] with a clean Near/Far seam
                col_xs = [251, 441, 659, 849, 1039]
                divider_x = 627
            lane_headers = [
                (col_xs[0] + tile_w // 2, "爱尔奎特", "Arcueid"),
                (col_xs[1] + tile_w // 2, "希耶尔",   "Ciel"),
                (col_xs[2] + tile_w // 2, "远野秋叶", "Akiha"),
                (col_xs[3] + tile_w // 2, "翡翠",     "Hisui"),
                (col_xs[4] + tile_w // 2, "琥珀",     "Kohaku"),
            ]

            for nid, (c, r) in FC_MASTER_POS.items():
                x = col_xs[c]
                y = tree_y0 + r * row_pitch
                rect_map[nid] = (x, y, tile_w, tile_h)
                nodes_out.append((nid, FC_NODE_MAP[nid], x, y, tile_w, tile_h))

            row19_bottom = tree_y0 + 19 * row_pitch + tile_h
            divider_y_end = row19_bottom + 6
            eclipse_bus_y = row19_bottom + 18

            # Centered wide 「月蝕」ECLIPSE card receiving all 5 routes
            ecl_w, ecl_h = (360, 130) if compact_mobile else (248, 92)
            ecl_x = area_center - ecl_w // 2
            ecl_y = tree_y0 + 20 * row_pitch + (24 if compact_mobile else 18)
            rect_map["ext_07"] = (ecl_x, ecl_y, ecl_w, ecl_h)
            nodes_out.append(("ext_07", FC_NODE_MAP["ext_07"], ecl_x, ecl_y, ecl_w, ecl_h))

            # All 6 Ciel-Sensei Dojos in one symmetric full-width row flush with col 0 .. col 4
            dojo_w, dojo_h, dojo_gap = (210, 116, 24) if compact_mobile else (142, 82, 18)
            dojo_y = tree_y0 + 21 * row_pitch + (38 if compact_mobile else 28)
            for idx, did in enumerate(FC_DOJO_IDS):
                dx = col_xs[0] + idx * (dojo_w + dojo_gap)
                rect_map[did] = (dx, dojo_y, dojo_w, dojo_h)
                nodes_out.append((did, FC_NODE_MAP[did], dx, dojo_y, dojo_w, dojo_h))

            for r, lbls in sorted(master_days.items()):
                if r == 20:
                    by = ecl_y
                elif r == 21:
                    by = dojo_y
                else:
                    by = tree_y0 + r * row_pitch
                day_bands.append((r, by, (by - (22 if compact_mobile else 17)) if r > 0 else None, lbls))

            canvas_h = dojo_y + dojo_h + 52

        elif view_id == "near":
            if compact_mobile:
                tree_y0 = 34
                row_pitch = 186
                tile_w, tile_h = 270, 142
                col_xs = [600, 1080]
            else:
                tree_y0 = 28
                row_pitch = 138
                tile_w, tile_h = 184, 102
                col_xs = [478, 782]
            lane_headers = [
                (col_xs[0] + tile_w // 2, "共通 · 爱尔奎特", "Common · Arcueid"),
                (col_xs[1] + tile_w // 2, "希耶尔线",       "Ciel Route"),
            ]

            keep = [nid for nid, n in FC_NODE_MAP.items() if n["cat"] in ("common", "arc", "ciel")]
            used_rows = sorted({FC_MASTER_POS[nid][1] for nid in keep})
            r_remap = {r: idx for idx, r in enumerate(used_rows)}
            days_map = {r_remap[r]: lbls for r, lbls in master_days.items() if r in r_remap}
            near_overrides = (
                {
                    7:  ["3 / Resurrection", "Against Chaos"],
                    10: ["4 / White Room"],
                    11: ["5 / Near Split"],
                    13: ["7 / Old Garden", "Scorching Rain"],
                    16: ["10 / Erosion"],
                    18: ["End / Near Side"],
                }
                if is_ui_en()
                else {
                    7:  ["3／真祖与混沌"],
                    10: ["4／同行与重聚"],
                    11: ["5／表线分歧"],
                    13: ["7／回忆之庭", "灼热之雨"],
                    16: ["10／惊醒与侵蚀"],
                    18: ["终／表线结局"],
                }
            )
            for mr, lbls in near_overrides.items():
                if mr in r_remap:
                    days_map[r_remap[mr]] = lbls

            for nid in keep:
                mc, mr = FC_MASTER_POS[nid]
                x = col_xs[mc]
                y = tree_y0 + r_remap[mr] * row_pitch
                rect_map[nid] = (x, y, tile_w, tile_h)
                nodes_out.append((nid, FC_NODE_MAP[nid], x, y, tile_w, tile_h))

            for r, lbls in sorted(days_map.items()):
                by = tree_y0 + r * row_pitch
                day_bands.append((r, by, (by - (22 if compact_mobile else 18)) if r > 0 else None, lbls))

            canvas_h = tree_y0 + len(used_rows) * row_pitch + 52

        elif view_id == "far":
            if compact_mobile:
                tree_y0 = 34
                row_pitch = 176
                tile_w, tile_h = 256, 136
                col_xs = [450, 840, 1230]
            else:
                tree_y0 = 28
                row_pitch = 130
                tile_w, tile_h = 174, 94
                col_xs = [385, 635, 885]
            lane_headers = [
                (col_xs[0] + tile_w // 2, "远野秋叶", "Akiha"),
                (col_xs[1] + tile_w // 2, "翡翠",     "Hisui"),
                (col_xs[2] + tile_w // 2, "琥珀",     "Kohaku"),
            ]

            far_nodes = [nid for nid, n in FC_NODE_MAP.items() if n["cat"] in ("akiha", "hisui", "kohaku")]
            far_rows = sorted({FC_MASTER_POS[nid][1] for nid in far_nodes})
            # Place com_05 cleanly on row 0 as Midnight Gate; Far Side rows start on row 1+
            r_remap = {r: idx + 1 for idx, r in enumerate(far_rows)}
            pos_map = {"com_05": (0, 0)}
            for nid in far_nodes:
                mc, mr = FC_MASTER_POS[nid]
                pos_map[nid] = (max(0, mc - 2), r_remap[mr])

            days_map = {r_remap[r]: lbls for r, lbls in master_days.items() if r in r_remap}
            if is_ui_en():
                days_map[0] = ["1 / Midnight Gate", "Near / Far Split"]
                far_overrides = {
                    4:  ["1 / Far Side", "Sleepless Night"],
                    7:  ["3 / Summer Mirage", "Day 3"],
                    10: ["4 / Crimson Omen", "Silent Maid"],
                    11: ["5 / Far Split"],
                    13: ["7 / Nightmare & Key"],
                    14: ["8 / Vermilion", "Afternoon Tea"],
                    15: ["9 / Pounding Heart"],
                    16: ["10 / Garden Ribbon"],
                    18: ["End / Far Side"],
                }
            else:
                days_map[0] = ["1／深夜分水岭", "表里分歧"]
                far_overrides = {
                    4:  ["1／里线入口", "远野家深渊"],
                    7:  ["3／盛夏幻影", "弓塚异变"],
                    10: ["4／茜之兆", "沉寂侍女"],
                    11: ["5／里线分歧"],
                    13: ["7／梦魇与真相"],
                    14: ["8／红发与暗流"],
                    15: ["9／心跳与暴走"],
                    16: ["10／庭院丝带"],
                    18: ["终／里线结局"],
                }
            for mr, lbls in far_overrides.items():
                if mr in r_remap:
                    days_map[r_remap[mr]] = lbls

            for nid, (c, r) in pos_map.items():
                x = col_xs[c]
                y = tree_y0 + r * row_pitch
                rect_map[nid] = (x, y, tile_w, tile_h)
                nodes_out.append((nid, FC_NODE_MAP[nid], x, y, tile_w, tile_h))

            for r, lbls in sorted(days_map.items()):
                by = tree_y0 + r * row_pitch
                day_bands.append((r, by, (by - (22 if compact_mobile else 18)) if r > 0 else None, lbls))

            canvas_h = tree_y0 + (len(far_rows) + 1) * row_pitch + 52

        else:  # "extra": Gracefully Centered Wide Eclipse + Centered 2x3 Ciel-Sensei Dojos
            lane_headers = [
                (area_center, "月蝕终章 · 知得留课堂", "Eclipse & Ciel-Sensei"),
            ]
            if compact_mobile:
                ecl_w, ecl_h = 480, 200
                ecl_x = area_center - ecl_w // 2
                ecl_y = 66
                dojo_w, dojo_h = 268, 142
                col_xs = [496, 868, 1240]
                row_ys = [342, 536]
            else:
                ecl_w, ecl_h = 344, 156
                ecl_x = area_center - ecl_w // 2
                ecl_y = 92
                dojo_w, dojo_h = 186, 104
                col_xs = [387, 629, 871]
                row_ys = [332, 474]
            rect_map["ext_07"] = (ecl_x, ecl_y, ecl_w, ecl_h)
            nodes_out.append(("ext_07", FC_NODE_MAP["ext_07"], ecl_x, ecl_y, ecl_w, ecl_h))

            for idx, did in enumerate(FC_DOJO_IDS):
                c = idx % 3
                r = idx // 3
                x = col_xs[c]
                y = row_ys[r]
                rect_map[did] = (x, y, dojo_w, dojo_h)
                nodes_out.append((did, FC_NODE_MAP[did], x, y, dojo_w, dojo_h))

            div_ecl_dojo = (ecl_y + ecl_h + row_ys[0]) // 2
            div_dojo_rows = (row_ys[0] + dojo_h + row_ys[1]) // 2
            if is_ui_en():
                day_bands = [
                    (0, ecl_y,     None,          ["ECLIPSE", "Grand Epilogue"]),
                    (1, row_ys[0], div_ecl_dojo,  ["Ciel-Sensei", "Lessons 1 - 3"]),
                    (2, row_ys[1], div_dojo_rows, ["Ciel-Sensei", "Specials & Extra"]),
                ]
            else:
                day_bands = [
                    (0, ecl_y,     None,          ["月蝕／ECLIPSE", "五线全通终章"]),
                    (1, row_ys[0], div_ecl_dojo,  ["番外／知得留", "第 1 ~ 3 讲"]),
                    (2, row_ys[1], div_dojo_rows, ["番外／知得留", "特别篇与补习"]),
                ]
            canvas_h = row_ys[1] + dojo_h + 60

        # Build crisp 2px monochrome orthogonal connector segments (x, y, w, h, color)
        segs = []
        for u, v, mode in FC_MASTER_EDGES:
            if u not in rect_map or v not in rect_map:
                continue
            x1, y1, w1, h1 = rect_map[u]
            x2, y2, w2, h2 = rect_map[v]
            cx1, by1 = x1 + w1 // 2, y1 + h1
            cx2, ty2 = x2 + w2 // 2, y2

            u_ok = is_fc_node_unlocked(FC_NODE_MAP[u])
            v_ok = is_fc_node_unlocked(FC_NODE_MAP[v])
            if mode in ("eclipse", "eclipse_side"):
                col = "#849fb9" if v_ok else "#344153"
            elif u_ok and v_ok:
                col = "#7b96b2"
            else:
                col = "#323f50"

            if mode == "fork_side":
                # Parallel fork from climax node down right gutter into GOOD/NORMAL ending's right edge
                gx = x1 + w1 + 10
                mid_y = by1 + 12
                ty_mid = y2 + h2 // 2
                segs.append((cx1 - 1, by1, 2, 12, col))
                segs.append((cx1 - 1, mid_y, gx - cx1 + 2, 2, col))
                segs.append((gx - 1, mid_y, 2, max(2, ty_mid - mid_y + 1), col))
                segs.append((x2 + w2, ty_mid - 1, max(2, gx - (x2 + w2) + 1), 2, col))
            elif mode == "eclipse_side":
                # TRUE ending exits left edge into left gutter -> merges cleanly onto Eclipse convergence bus
                gx = x1 - 10
                sy_mid = y1 + h1 // 2
                bus_y = eclipse_bus_y if eclipse_bus_y is not None else (ty2 - 20)
                segs.append((gx, sy_mid - 1, max(2, x1 - gx), 2, col))
                segs.append((gx - 1, sy_mid - 1, 2, max(2, bus_y - sy_mid + 2), col))
                lx = min(gx, cx2)
                rx = max(gx, cx2)
                segs.append((lx - 1, bus_y, (rx - lx) + 2, 2, col))
                if ty2 > bus_y:
                    segs.append((cx2 - 1, bus_y, 2, ty2 - bus_y, col))
            elif mode == "eclipse":
                bus_y = eclipse_bus_y if eclipse_bus_y is not None else (ty2 - 20)
                if bus_y > by1:
                    segs.append((cx1 - 1, by1, 2, bus_y - by1, col))
                lx = min(cx1, cx2)
                rx = max(cx1, cx2)
                segs.append((lx - 1, bus_y, (rx - lx) + 2, 2, col))
                if ty2 > bus_y:
                    segs.append((cx2 - 1, bus_y, 2, ty2 - bus_y, col))
            elif mode == "horiz" and y1 == y2:
                lx = min(x1 + w1, x2 + w2)
                rx = max(x1, x2)
                if rx > lx:
                    segs.append((lx, y1 + h1 // 2 - 1, rx - lx, 2, col))
            elif cx1 == cx2:
                if ty2 > by1:
                    segs.append((cx1 - 1, by1, 2, ty2 - by1, col))
            else:
                mid_y = (by1 + 12) if mode == "split" else (ty2 - 12)
                if mid_y > by1:
                    segs.append((cx1 - 1, by1, 2, mid_y - by1, col))
                lx = min(cx1, cx2)
                rx = max(cx1, cx2)
                segs.append((lx - 1, mid_y, (rx - lx) + 2, 2, col))
                if ty2 > mid_y:
                    segs.append((cx2 - 1, mid_y, 2, ty2 - mid_y, col))

        return {
            "nodes": nodes_out,
            "segs": segs,
            "day_bands": day_bands,
            "lane_headers": lane_headers,
            "divider_x": divider_x,
            "divider_y_end": divider_y_end,
            "day_right_x": day_right_x,
            "canvas_w": canvas_w,
            "canvas_h": canvas_h,
        }


screen flowchart():
    tag menu

    $ is_small = renpy.variant("small")
    $ active_here_id = current_fc_node_id if (not main_menu and current_fc_node_id) else None
    default current_view = "all"
    default selected_id = (current_fc_node_id if (not main_menu and current_fc_node_id) else "com_00")
    default mobile_detail_open = False

    $ sel_node = get_flowchart_node(selected_id)
    $ sel_unlocked = is_fc_node_unlocked(sel_node)
    $ is_sel_here = bool(active_here_id and sel_node["id"] == active_here_id)
    $ is_sel_eclipse = (sel_node["id"] == "ext_07")
    $ is_sel_ending = (sel_node["id"] in ("arc_09", "arc_10", "ciel_06", "ciel_07", "aki_08", "aki_09", "his_06", "his_07", "koh_06"))
    $ _, _, _, au, at, ap = get_fc_stats("all")
    $ cleared_cnt = get_cleared_endings_count()
    $ fc_layout = get_fc_view_layout(current_view, compact_mobile=is_small)
    $ tree_nodes = fc_layout["nodes"]
    $ tree_segs = fc_layout["segs"]
    $ day_bands = fc_layout["day_bands"]
    $ lane_hdrs = fc_layout["lane_headers"]
    $ divider_x = fc_layout["divider_x"]
    $ divider_y_end = fc_layout["divider_y_end"]
    $ day_right_x = fc_layout["day_right_x"]
    $ canvas_w = fc_layout["canvas_w"]
    $ canvas_h = fc_layout["canvas_h"]
    $ vp_w = FC_VP_W_MOBILE if is_small else FC_VP_W
    $ vp_h = FC_VP_H_MOBILE if is_small else FC_VP_H
    $ tree_card_w = 1808 if is_small else 1276
    $ tree_card_y = 108 if is_small else 98
    $ tree_card_h = 908 if is_small else 940
    $ hdr_h = 56 if is_small else 46
    $ init_y_frac = get_fc_initial_yfrac(current_view, active_here_id, compact_mobile=is_small) if active_here_id else 0.0

    # Unified Sitewide Frosted Mist Backdrop (same as Sound Test, Gallery & Preferences)
    add "gui/game_menu.webp"

    # --------------------------------------------------------------------------
    # Airy Transparent Top Bar (Music Room Style, Aligned with Main Card(s))
    # --------------------------------------------------------------------------
    hbox:
        xpos 56
        ypos (24 if is_small else 27)
        xsize 1808

        hbox:
            spacing (20 if is_small else 26)
            yalign 0.5

            hbox:
                spacing 12
                yalign 0.5
                text ui_tr("物语图谱", "Flowchart") size (32 if is_small else 28) color "#eef4fa" font "fonts/lxgw_xihei.ttf" yalign 0.5
                if not is_ui_en() and not is_small:
                    text "FLOWCHART" size 12 color "#7d92a8" font "fonts/lxgw_xihei.ttf" kerning 2 yalign 0.58

            frame:
                background Frame("gui/mist/seg_track.png", 26, 22)
                padding (5, 4)
                yalign 0.5
                hbox:
                    spacing (6 if is_small else 4)
                    for vid, vlbl_zh, vlbl_en in FC_VIEW_TABS:
                        $ is_v = (current_view == vid)
                        button:
                            id f"fc_tab_{vid}"
                            action [SetScreenVariable("current_view", vid), SetScreenVariable("mobile_detail_open", False), Function(fc_scroll_to_top)]
                            ysize (52 if is_small else 34)
                            background (Frame("gui/mist/pill_active.png", 18, 14) if is_v else None)
                            hover_background (Frame("gui/mist/pill_active.png", 18, 14) if is_v else Frame("gui/mist/pill_hover.png", 18, 14))
                            padding ((22, 0) if is_small else (16, 0))
                            text ui_tr(vlbl_zh, vlbl_en) size (18 if is_small else 14) color ("#ffffff" if is_v else "#95a7bc") font "fonts/lxgw_xihei.ttf" yalign 0.5

        hbox:
            xalign 1.0
            yalign 0.5
            spacing 14

            text (f"{cleared_cnt}/9 · {au}/{at}" if is_small else (f"Endings {cleared_cnt}/9 · Nodes {au}/{at}" if is_ui_en() else f"结局 {cleared_cnt}/9 · 节点 {au}/{at}")) size (16 if is_small else 13) color "#8da0b5" font "fonts/lxgw_xihei.ttf" yalign 0.5

            if active_here_id:
                button:
                    id "fc_locate_btn"
                    action [SetScreenVariable("current_view", "all"), SetScreenVariable("selected_id", active_here_id), Function(fc_scroll_to_node, "all", active_here_id, is_small)]
                    ysize (54 if is_small else 38)
                    background Frame("gui/mist/pill_idle.png", 18, 14)
                    hover_background Frame("gui/mist/pill_hover.png", 18, 14)
                    padding ((22, 0) if is_small else (16, 0))
                    hbox:
                        yalign 0.5
                        spacing 7
                        add Transform("gui/mist/dot_accent.png", zoom=0.72) yalign 0.5
                        text ui_tr("定位当前", "Locate") size (17 if is_small else 13) color "#dce8f5" hover_color "#ffffff" font "fonts/lxgw_xihei.ttf" yalign 0.5

            button:
                id "fc_return_btn"
                action Return()
                ysize (54 if is_small else 38)
                background Frame("gui/mist/pill_idle.png", 18, 14)
                hover_background Frame("gui/mist/pill_hover.png", 18, 14)
                padding ((26, 0) if is_small else (18, 0))
                text ui_tr("返回", "Back") size (18 if is_small else 14) color "#d6e2ef" hover_color "#ffffff" font "fonts/lxgw_xihei.ttf" yalign 0.5

    # --------------------------------------------------------------------------
    # MAIN / LEFT FROSTED GLASS CARD: Sticky Lane Headers + Chronological Tree
    # --------------------------------------------------------------------------
    frame:
        xpos 56
        ypos tree_card_y
        xsize tree_card_w
        ysize tree_card_h
        background Frame("gui/mist/card.png", 24, 24)
        padding (0, 0)

        fixed:
            xfill True
            yfill True

            # Internal Sticky Column Header Bar (Monochrome Cool Silver-Gray)
            fixed:
                xpos 0
                ypos 0
                xsize tree_card_w
                ysize hdr_h

                text ui_tr("天数 / 章节", "Day / Chapter") xpos (12 + day_right_x) xanchor 1.0 yalign 0.5 size (16 if is_small else 12) color "#72859b" font "fonts/lxgw_xihei.ttf"

                for lcx, llbl_zh, llbl_en in lane_hdrs:
                    text ui_tr(llbl_zh, llbl_en) xpos (12 + lcx) xanchor 0.5 yalign 0.5 size (18 if is_small else 13) color "#99acc2" font "fonts/lxgw_xihei.ttf"

                if divider_x is not None:
                    add Solid("#dce8f51c", xsize=1, ysize=(22 if is_small else 18)) xpos (12 + divider_x) yalign 0.5

                add Solid("#dce8f518", xsize=(tree_card_w - 28), ysize=1) xpos 14 ypos (hdr_h - 1)

            # Scrollable Chronological Tree Viewport (inset neatly inside rounded card)
            viewport:
                id "fc_vp"
                xpos 12
                ypos hdr_h
                xsize vp_w
                ysize vp_h
                yinitial init_y_frac
                scrollbars "vertical"
                vscrollbar_unscrollable "hide"
                side_spacing 4
                mousewheel True
                draggable True
                pagekeys True

                fixed:
                    xsize canvas_w
                    ysize canvas_h

                    # Layer 0: Ultra-subtle Near / Far Vertical Seam (only in All Routes view)
                    if divider_x is not None and divider_y_end > 0:
                        add Solid("#dce8f512", xsize=1, ysize=divider_y_end) xpos divider_x ypos 6

                    # Layer 1: Hairline Day Dividers & Right-Aligned Day Titles
                    for r_idx, band_y, div_y, day_lbls in day_bands:
                        if div_y is not None:
                            add Solid("#dce8f514", xsize=(canvas_w - 32), ysize=1) xpos 16 ypos div_y

                        vbox:
                            xpos day_right_x
                            xanchor 1.0
                            ypos (band_y + 4)
                            spacing 4
                            for dl_i, dl_txt in enumerate(day_lbls):
                                text dl_txt:
                                    xalign 1.0
                                    size ((20 if dl_i == 0 else 15) if is_small else (16 if (dl_i == 0 and is_ui_en()) else (17 if dl_i == 0 else 12)))
                                    color ("#dce6f2" if dl_i == 0 else "#778a9f")
                                    font "fonts/lxgw_xihei.ttf"

                    # Layer 2: Crisp 2px Monochrome Orthogonal Connector Lines
                    for sx, sy, sw, sh, scol in tree_segs:
                        add Solid(scol, xsize=sw, ysize=sh) xpos sx ypos sy

                    # Layer 3: Rounded-Corner Scene Thumbnail Nodes with Single-Line Bottom Captions
                    for nid, node, nx, ny, nw, nh in tree_nodes:
                        $ nu = is_fc_node_unlocked(node)
                        $ is_sel = (selected_id == nid)
                        $ is_here = bool(active_here_id and nid == active_here_id)
                        $ is_ecl = (nid == "ext_07")
                        $ badge = FC_ENDING_BADGES.get(nid, "")
                        $ short_txt = fc_short_label(nid)

                        button:
                            id f"fc_node_{nid}"
                            if is_small:
                                action [SetScreenVariable("selected_id", nid), SetScreenVariable("mobile_detail_open", True)]
                            else:
                                action SetScreenVariable("selected_id", nid)
                            xpos nx
                            ypos ny
                            xsize nw
                            ysize nh
                            padding (0, 0)
                            background (fc_make_node_bg(node, nw, nh, bright=is_sel) if nu else FC_NODE_LOCKED_FRAME)
                            hover_background (fc_make_node_bg(node, nw, nh, bright=True) if nu else FC_NODE_LOCKED_FRAME)
                            foreground (FC_RIM_SEL if is_sel else (FC_RIM_HERE if is_here else (FC_RIM_IDLE if nu else None)))
                            hover_foreground (FC_RIM_SEL if is_sel else FC_RIM_HOVER)

                            fixed:
                                xfill True
                                yfill True

                                if nu:
                                    # Monochrome Current Position Tag (top-left)
                                    if is_here:
                                        frame:
                                            xpos 6
                                            ypos 6
                                            background FC_BADGE_FRAME
                                            padding ((9, 3) if is_small else (7, 2))
                                            hbox:
                                                spacing 5
                                                yalign 0.5
                                                add Transform("gui/mist/dot_accent.png", zoom=0.65) yalign 0.5
                                                text ui_tr("当前", "Here") size (14 if is_small else 10) color "#e6f1fc" font "fonts/lxgw_xihei.ttf" yalign 0.5

                                    # Monochrome Ending / Eclipse Tag (top-right)
                                    if badge:
                                        frame:
                                            xalign 0.96
                                            ypos 6
                                            background FC_BADGE_FRAME
                                            padding ((9, 3) if is_small else (7, 2))
                                            text badge size (14 if is_small else 10) color "#dce8f5" font "fonts/lxgw_xihei.ttf"

                                    # Concise Single-Line Chapter Caption along bottom scrim
                                    if is_ecl:
                                        text short_txt:
                                            xalign 0.5
                                            yalign 0.91
                                            size ((20 if current_view == "extra" else 18) if is_small else (14 if current_view == "extra" else 12))
                                            color ("#ffffff" if is_sel else "#e2ecf7")
                                            font "fonts/lxgw_xihei.ttf"
                                    else:
                                        text short_txt:
                                            xpos (12 if is_small else 9)
                                            yalign 0.91
                                            xmaximum (nw - (24 if is_small else 18))
                                            size ((17 if is_ui_en() else 19) if is_small else (11 if (is_ui_en() or nw <= 145) else 12))
                                            color ("#ffffff" if is_sel else "#dce7f3")
                                            font "fonts/lxgw_xihei.ttf"
                                else:
                                    add Transform("gui/icons/lock.png", zoom=(0.56 if is_small else 0.40), alpha=0.55) xalign 0.5 yalign 0.36
                                    text ui_tr("？？？", "???") size (17 if is_small else 12) color "#687a90" font "fonts/lxgw_xihei.ttf" xalign 0.5 yalign 0.84

    $ en_day_tag, en_sub_line, en_title_line, en_desc_line, en_branch_line = fc_en_detail_fields(sel_node)
    $ status_txt = ui_tr("未解锁", "Locked") if not sel_unlocked else (ui_tr("当前进度", "Current") if is_sel_here else (ui_tr("月蝕终章", "Eclipse") if is_sel_eclipse else (ui_tr("结局节点", "Ending") if is_sel_ending else ui_tr("本场景", "Scene"))))
    $ jump_lbl = ui_tr("开启「月蝕」隐藏终章", "Play ECLIPSE Epilogue") if is_sel_eclipse else (ui_tr("从此节点跃迁续玩", "Jump to This Branch") if sel_node["mode"] == "continue" else ui_tr("观看知得留课堂", "Watch Ciel-Sensei Lesson"))

    # --------------------------------------------------------------------------
    # DETAIL PANEL: Desktop/Tablet Side Card OR Phone Tap-to-Open Modal Drawer
    # --------------------------------------------------------------------------
    if not is_small:
        frame:
            xpos 1360
            ypos 98
            xsize 504
            ysize 940
            background Frame("gui/mist/card.png", 24, 24)
            padding (22, 22)

            fixed:
                xsize 460
                ysize 896

                vbox:
                    xsize 460
                    spacing 0

                    # 1. Rounded 12px Scene Artwork Preview (460x288)
                    fixed:
                        xsize 460
                        ysize 288
                        add Frame("gui/mist/thumb_bg.png", 16, 16) xsize 460 ysize 288

                        if sel_unlocked:
                            if renpy.loadable(sel_node["thumb"]):
                                add fc_make_preview_bg(sel_node, 460, 288) xalign 0.5 yalign 0.5
                            else:
                                text ui_tr("预览图未导入", "Preview Unavailable") size 14 color "#73879e" font "fonts/lxgw_xihei.ttf" xalign 0.5 yalign 0.5

                            text (en_day_tag if is_ui_en() else sel_node["day"]):
                                xpos 14
                                yalign 0.94
                                size 12
                                color "#d4e1ef"
                                font "fonts/lxgw_xihei.ttf"
                        else:
                            vbox:
                                xalign 0.5
                                yalign 0.5
                                spacing 12
                                add Transform("gui/icons/lock.png", zoom=0.76, alpha=0.60) xalign 0.5
                                text ui_tr("命运之线尚未探明", "Locked Scenario Node") size 15 color "#70849a" font "fonts/lxgw_xihei.ttf" xalign 0.5

                        # Top-Right Monochrome Status Capsule
                        frame:
                            xalign 0.96
                            ypos 12
                            background FC_BADGE_FRAME
                            padding (12, 4)
                            text status_txt size 12 color ("#8597ac" if not sel_unlocked else ("#cfe6fc" if is_sel_here else "#e4eef8")) font "fonts/lxgw_xihei.ttf"

                    null height 24

                    # 2. Subtitle + Main Title
                    vbox:
                        xsize 460
                        spacing 6
                        if sel_unlocked:
                            text (en_sub_line if is_ui_en() else sel_node["sub"]) size 12 color "#7489a0" font "fonts/lxgw_xihei.ttf" kerning 1
                            text (en_title_line if is_ui_en() else sel_node["title"]) size (21 if is_ui_en() else 23) color "#eef4fa" font "fonts/lxgw_xihei.ttf"
                        else:
                            text "LOCKED SCENARIO NODE" size 12 color "#687b92" font "fonts/lxgw_xihei.ttf" kerning 1
                            text ui_tr("？？？ · 未探明章节", "??? · Locked Chapter") size 22 color "#7e90a6" font "fonts/lxgw_xihei.ttf"

                    null height 18
                    add Solid("#dce8f516", xsize=460, ysize=1)
                    null height 18

                    # 3. Scenario Synopsis
                    text ((en_desc_line if is_ui_en() else sel_node["desc"]) if sel_unlocked else ui_tr("此处深埋着尚未探明的因果脉络。在正篇中亲历对应分支后，即可驱散迷雾并随时从此跃迁。", "Reach this branch during normal gameplay to unlock direct timeline jumping.")):
                        xsize 460
                        size 15
                        color ("#b8c8da" if sel_unlocked else "#75889e")
                        font "fonts/lxgw_xihei.ttf"
                        line_spacing 8

                    null height 28

                    # 4. Nested Dark Translucent Rounded Metadata Box
                    frame:
                        xsize 460
                        yminimum 148
                        background FC_META_BOX_FRAME
                        padding (18, 16)

                        vbox:
                            xsize 424
                            spacing 12

                            hbox:
                                spacing 16
                                text ui_tr("出场人物", "Characters") size 12 color "#72879e" font "fonts/lxgw_xihei.ttf" yalign 0.0 yoffset 1
                                text ((fc_translate_cast(sel_node["cast"]) if is_ui_en() else sel_node["cast"]) if sel_unlocked else "—") size 13 color ("#c9d7e6" if sel_unlocked else "#6c7f95") font "fonts/lxgw_xihei.ttf" yalign 0.0

                            add Solid("#dce8f512", xsize=424, ysize=1)

                            vbox:
                                spacing 6
                                text ui_tr("分支说明", "Branch Notes") size 12 color "#72879e" font "fonts/lxgw_xihei.ttf"
                                text ((en_branch_line if is_ui_en() else sel_node["branch_info"]) if sel_unlocked else ui_tr("前置分支尚未触发。", "Prerequisite branch not yet reached.")):
                                    xsize 424
                                    size 13
                                    color ("#9db0c4" if sel_unlocked else "#6c7f95")
                                    font "fonts/lxgw_xihei.ttf"
                                    line_spacing 5

                # 5. Bottom-Aligned Monochrome Frosted Capsule Action Button
                if sel_unlocked:
                    button:
                        id "fc_jump_btn"
                        action (
                            Confirm(ui_tr("确定要跃迁至该章节并重置当前未保存进度吗？", "Jump to this chapter?\nUnsaved progress will be lost."), [
                                SetVariable("flowchart_target_node_id", sel_node["id"]),
                                Start("flowchart_jump_dispatcher"),
                            ]) if not main_menu else [
                                SetVariable("flowchart_target_node_id", sel_node["id"]),
                                Start("flowchart_jump_dispatcher"),
                            ]
                        )
                        activate_sound "audio/ui_choice.wav"
                        xsize 460
                        ysize 50
                        yalign 1.0
                        background Frame("gui/mist/pill_active.png", 22, 18)
                        hover_background Frame("gui/mist/pill_hover.png", 22, 18)
                        text jump_lbl size 15 color "#eef4fa" hover_color "#ffffff" font "fonts/lxgw_xihei.ttf" xalign 0.5 yalign 0.5
                else:
                    frame:
                        xsize 460
                        ysize 50
                        yalign 1.0
                        background Frame("gui/mist/pill_idle.png", 22, 18)
                        text ui_tr("需在正篇中亲历此分支后方可跃迁", "Unlock in main story to jump here") size 14 color "#77899f" font "fonts/lxgw_xihei.ttf" xalign 0.5 yalign 0.5

    elif mobile_detail_open:
        # Mobile Tap-to-Open Frosted Detail Sheet (elevated translucent glass opacity for crisp legibility)
        button:
            xfill True
            yfill True
            background Solid("#060a12b4")
            hover_sound None
            action SetScreenVariable("mobile_detail_open", False)

        frame:
            xalign 0.5
            yalign 0.5
            xsize 1360
            background FC_MOBILE_SHEET_FRAME
            padding (34, 30)

            vbox:
                xfill True
                spacing 22

                hbox:
                    xfill True
                    spacing 28

                    # Left: Scene Preview
                    fixed:
                        xsize 480
                        ysize 320
                        add Frame("gui/mist/thumb_bg.png", 16, 16) xsize 480 ysize 320
                        if sel_unlocked:
                            if renpy.loadable(sel_node["thumb"]):
                                add fc_make_preview_bg(sel_node, 480, 320) xalign 0.5 yalign 0.5
                            else:
                                text ui_tr("预览图未导入", "Preview Unavailable") size 18 color "#73879e" font "fonts/lxgw_xihei.ttf" xalign 0.5 yalign 0.5
                            text (en_day_tag if is_ui_en() else sel_node["day"]) xpos 16 yalign 0.93 size 16 color "#d4e1ef" font "fonts/lxgw_xihei.ttf"
                        else:
                            vbox:
                                xalign 0.5
                                yalign 0.5
                                spacing 12
                                add Transform("gui/icons/lock.png", zoom=0.88, alpha=0.60) xalign 0.5
                                text ui_tr("命运之线尚未探明", "Locked Scenario Node") size 19 color "#70849a" font "fonts/lxgw_xihei.ttf" xalign 0.5
                        frame:
                            xalign 0.96
                            ypos 12
                            background FC_BADGE_FRAME
                            padding (14, 5)
                            text status_txt size 15 color ("#8597ac" if not sel_unlocked else ("#cfe6fc" if is_sel_here else "#e4eef8")) font "fonts/lxgw_xihei.ttf"

                    # Right: Title, Synopsis & Metadata
                    vbox:
                        xsize 784
                        spacing 14

                        if sel_unlocked:
                            text (en_sub_line if is_ui_en() else sel_node["sub"]) size 15 color "#7489a0" font "fonts/lxgw_xihei.ttf" kerning 1
                            text (en_title_line if is_ui_en() else sel_node["title"]) size 28 color "#eef4fa" font "fonts/lxgw_xihei.ttf"
                        else:
                            text "LOCKED SCENARIO NODE" size 15 color "#687b92" font "fonts/lxgw_xihei.ttf" kerning 1
                            text ui_tr("？？？ · 未探明章节", "??? · Locked Chapter") size 28 color "#7e90a6" font "fonts/lxgw_xihei.ttf"

                        add Solid("#dce8f518", xsize=784, ysize=1)

                        text ((en_desc_line if is_ui_en() else sel_node["desc"]) if sel_unlocked else ui_tr("此处深埋着尚未探明的因果脉络。在正篇中亲历对应分支后，即可驱散迷雾并随时从此跃迁。", "Reach this branch during normal gameplay to unlock direct timeline jumping.")):
                            xsize 784
                            size 19
                            color ("#c2d2e4" if sel_unlocked else "#75889e")
                            font "fonts/lxgw_xihei.ttf"
                            line_spacing 8

                        frame:
                            xfill True
                            background FC_META_BOX_FRAME
                            padding (20, 16)
                            vbox:
                                spacing 10
                                text (
                                    (f"Characters: {fc_translate_cast(sel_node['cast'])}" if is_ui_en() else f"出场人物：{sel_node['cast']}")
                                    if sel_unlocked else ui_tr("出场人物：—", "Characters: —")
                                ) size 17 color ("#c9d7e6" if sel_unlocked else "#6c7f95") font "fonts/lxgw_xihei.ttf"
                                text (
                                    (en_branch_line if is_ui_en() else sel_node["branch_info"])
                                    if sel_unlocked else ui_tr("前置分支尚未触发。", "Prerequisite branch not yet reached.")
                                ) size 16 color ("#9db0c4" if sel_unlocked else "#6c7f95") font "fonts/lxgw_xihei.ttf" line_spacing 6

                hbox:
                    xfill True
                    spacing 18
                    if sel_unlocked:
                        button:
                            id "fc_jump_btn"
                            action (
                                Confirm(ui_tr("确定要跃迁至该章节并重置当前未保存进度吗？", "Jump to this chapter?\nUnsaved progress will be lost."), [
                                    SetVariable("flowchart_target_node_id", sel_node["id"]),
                                    Start("flowchart_jump_dispatcher"),
                                ]) if not main_menu else [
                                    SetVariable("flowchart_target_node_id", sel_node["id"]),
                                    Start("flowchart_jump_dispatcher"),
                                ]
                            )
                            activate_sound "audio/ui_choice.wav"
                            xsize 980
                            ysize 70
                            background Frame("gui/mist/pill_active.png", 24, 18)
                            hover_background Frame("gui/mist/pill_hover.png", 24, 18)
                            text jump_lbl size 22 color "#ffffff" font "fonts/lxgw_xihei.ttf" xalign 0.5 yalign 0.5
                    else:
                        frame:
                            xsize 980
                            ysize 70
                            background Frame("gui/mist/pill_idle.png", 24, 18)
                            text ui_tr("需在正篇中亲历此分支后方可跃迁", "Unlock in main story to jump here") size 19 color "#77899f" font "fonts/lxgw_xihei.ttf" xalign 0.5 yalign 0.5

                    button:
                        action SetScreenVariable("mobile_detail_open", False)
                        xsize 294
                        ysize 70
                        background Frame("gui/mist/pill_idle.png", 24, 18)
                        hover_background Frame("gui/mist/pill_hover.png", 24, 18)
                        text ui_tr("关闭", "Close") size 21 color "#dce6f2" font "fonts/lxgw_xihei.ttf" xalign 0.5 yalign 0.5

    if is_small and mobile_detail_open:
        key "K_ESCAPE" action SetScreenVariable("mobile_detail_open", False)
        key "K_AC_BACK" action SetScreenVariable("mobile_detail_open", False)
        key "game_menu" action SetScreenVariable("mobile_detail_open", False)
    else:
        key "K_ESCAPE" action Return()
        key "K_AC_BACK" action Return()
        key "game_menu" action Return()

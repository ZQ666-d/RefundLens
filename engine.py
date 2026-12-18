"""本地合同筛查：逐句命中、逐项列式。金额以分为单位；不根据常识填补合同。"""

from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
import re
import unicodedata

SLOTS = {"price": "费用明细页", "terms": "退费条款页", "chat": "销售聊天记录", "proof": "付款凭证"}
CIVIL = "https://www.court.gov.cn/zixun/xiangqing/233181.html"
CONSUMER = "https://flk.npc.gov.cn/"
LAWS = {
    "496": (
        "《民法典》第496条",
        "对有重大利害关系的格式条款，提供方应合理提示，并按要求说明。未尽义务致对方未注意或理解时，可主张该条款不成为合同内容。",
        CIVIL,
    ),
    "497": (
        "《民法典》第497条",
        "格式条款如不合理地免除或减轻提供方责任、加重对方责任、限制对方主要权利，或排除对方主要权利，可能无效。",
        CIVIL,
    ),
    "498": (
        "《民法典》第498条",
        "格式条款应按通常理解解释；有两种以上解释时，作不利于提供方的解释。格式与非格式条款不一致时，采用非格式条款。",
        CIVIL,
    ),
    "585": (
        "《民法典》第585条",
        "约定的违约金过分高于实际损失时，可请求人民法院或仲裁机构适当减少，并非可以自行免付。",
        CIVIL,
    ),
    "26": (
        "《消费者权益保护法》第26条",
        "经营者应显著提示与消费者有重大利害关系的内容，不得借格式条款作出对消费者不公平、不合理的规定。是否适用取决于具体交易。",
        CONSUMER,
    ),
}
# 编号、识别词、风险名称、通俗解释、法条、现场确认句。第 20 项为跨材料比对。
RULES = [
    (
        "attendance",
        r"出勤|考勤|缺勤|到课|签到|旷课|请假",
        "出勤率与签到要求",
        "请假、迟到或漏签到可能影响退费资格。",
        "496",
        "请假会影响出勤率吗？漏签到后可以补签吗？",
    ),
    (
        "homework",
        r"作业|打卡|模考|阶段测试|任务完成率",
        "作业与打卡要求",
        "退费可能与作业完成率、模考或打卡记录挂钩。",
        "496",
        "我的作业和打卡记录以哪里为准，有补交机会吗？",
    ),
    (
        "exam",
        r"缺考|弃考|未参加.{0,6}考试|准考证|成绩单|参加全部考试",
        "考试与成绩证明",
        "缺考或不能提供成绩证明，可能影响申请。",
        "496",
        "我需要参加哪些考试，提交哪些成绩证明？",
    ),
    (
        "early",
        r"中途|退课|退学|单方解除|主动退出|提前解约|个人原因",
        "中途退出限制",
        "主动退班和参加考试但未通过，可能适用两种算法。",
        "497",
        "如果我中途退课，未上的课时具体退多少钱？",
    ),
    (
        "change",
        r"换班|转班|转让|换机构|更换院校|变更.{0,5}专业|更换专业",
        "换班或更改报考目标",
        "变更报考目标或班型可能影响原退费约定。",
        "498",
        "如果我换专业或换班，原来的退费约定还算数吗？",
    ),
    (
        "activation",
        r"激活|开通.{0,6}(?:课程|账号|网课)|一经开课|开课后|一经报名|签约后|下载资料",
        "开通或开课限制",
        "签约、激活账号与实际听课可能被当作不同的起算点。",
        "497",
        "如果我只开通账号但没有听课，退费怎么算？",
    ),
    (
        "deadline",
        r"逾期|过期|期限内|[0-9一二三四五六七八九十两]+个?(?:工作)?[日天]内.{0,10}(?:申请|提交|办理)|申请期限",
        "退费申请期限",
        "要分清从哪天开始算、最后一天到几点，以及如何证明已经提交。",
        "496",
        "最晚要在哪一天提交退费申请？在哪里提交，怎么拿到回执？",
    ),
    (
        "eligibility",
        r"国家线|院校线|调剂|拟录取|第一志愿|复试线|认定为通过|视为通过",
        "“通过”标准可能不同",
        "达到分数线、获得调剂资格与最终录取不是同一件事。",
        "498",
        "我没被第一志愿录取但过了国家线，能按未通过退费吗？",
    ),
    (
        "materials",
        r"资料费|教材费|讲义费|书本费|材料费",
        "资料费用",
        "需分清资料费是否包含在总价内、未领资料是否仍扣费。",
        "26",
        "我没领或退回资料时，资料费还扣吗？",
    ),
    (
        "service",
        r"服务费|管理费|咨询费|手续费|平台费|技术费|注册费|报名费",
        "服务类扣款",
        "服务费可能在学费外另扣，要核对收费项目和具体金额。",
        "26",
        "我的服务费对应什么服务，会和其他项目重复扣吗？",
    ),
    (
        "hours",
        r"课时费|已上课|已消耗|按原价|已学课时|每课时|课时单价|已使用课时",
        "已上课时如何计费",
        "按原价而非折后价扣除已用课时，会改变能退的余额。",
        "498",
        "我已上的课按原价还是实付单价扣，能举例算一遍吗？",
    ),
    (
        "penalty",
        r"违约金|违约费|解约金|赔偿金",
        "违约金",
        "违约金和已提供的服务费用可能是两笔不同扣款。",
        "585",
        "我解约时违约金的计算基数和损失依据是什么？",
    ),
    (
        "deposit",
        r"定金|订金|占位费|留位费|预付款",
        "预付费用性质",
        "名称不同不能直接判断能否退，请确认该笔款项是否抵扣学费。",
        "498",
        "我付的这笔预付款能抵学费吗，不报名如何处理？",
    ),
    (
        "discount",
        r"赠品|赠课|赠送|优惠差价|优惠回收|折扣取消|恢复原价",
        "退费时的赠品和优惠处理",
        "退费时有可能要补回优惠或按标价扣赠品。",
        "26",
        "我退费时会扣回赠品或优惠吗，金额写在哪里？",
    ),
    (
        "delay",
        r"到账|退款周期|退费周期|分期退|工作日内.{0,8}(?:退回|退款|返还|退还)",
        "到账时间",
        "申请获批后，退款不一定当天到账。请分别确认审核和到账时间。",
        "496",
        "我交齐材料后最晚哪天到账，延期怎么处理？",
    ),
    (
        "oral",
        r"口头|聊天记录|以.{0,6}(?:本协议|书面|合同)为准|销售承诺|宣传资料",
        "宣传与书面约定",
        "口头承诺和合同范围可能不一致，请把具体承诺写进补充协议。",
        "498",
        "我能请您把刚才承诺的退费条件写进合同吗？",
    ),
    (
        "unilateral",
        r"最终解释权|有权单方|单方变更|随时调整|概不负责|免责条款",
        "单方解释或调整",
        "机构可能保留解释或变更条件的权力，需要明确变更边界。",
        "497",
        "我不同意后续变更时，能按原约定办理吗？",
    ),
    (
        "partial",
        r"(?:退还|退回|退费|返还|退款|扣除|扣收|收取|扣款|退)[^。；]{0,14}\d+(?:\.\d+)?%",
        "按比例计算",
        "先确认百分比代表退还还是扣除，再确认按总价还是实付计算。",
        "498",
        "我想确认这个比例是退给我还是扣掉，基数是多少？",
    ),
    (
        "block",
        r"不(?:予|再|可|能|给|支持|接受|办理)?退(?:还|款|费|学费)?|概不退|无权.{0,3}退费|取消退费资格|放弃退费|不享受退费|不符合退费条件|不返还",
        "不退费限制",
        "这句话可能影响全部或部分退费，需要确认对象和触发条件。",
        "497",
        "哪些情况不能退费？有没有例外或补救办法？",
    ),
]
BLOCK = re.compile(RULES[-1][1])
FEE = r"资料费|教材费|讲义费|书本费|材料费|服务费|管理费|咨询费|手续费|平台费|技术费|注册费|报名费|违约金|课时费|定金|订金|占位费|留位费|工本费|学杂费"
NUM = r"(?:\d+(?:\.\d{1,2})?)"
COST = r"(?:合计|总计|总价|应付金额|培训费用?|课程费用?|学费|合同金额|报名金额|实付(?:金额)?|已支付|付款金额|支付金额|收款金额|交易金额|价款|总金额|费用总额)"


def norm(text):
    text = unicodedata.normalize("NFKC", str(text)).replace("−", "-")
    text = re.sub(r"(?<=\d),(?=\d{3}(?:\D|$))", "", text)
    return re.sub(r"[ \t\r\u200b]", "", text)


def cents(value):
    try:
        n = Decimal(str(value))
        if not n.is_finite() or not 0 <= n <= 100000000:
            return None
        return int((n * 100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    except (ValueError, InvalidOperation, TypeError):
        return None


def yuan(n):
    return "¥" + f"{n / 100:,.2f}".rstrip("0").rstrip(".")


def sentences(raw):
    # 只在明显的换行断句处拼接，不将不同金额项目合成同一条款。
    txt = norm(raw)
    txt = re.sub(r"([:¥、,]|(?:扣除|退还|不得|不予|低于|收取|不低于))\n+", r"\1", txt)
    return [s.strip() for s in re.split(r"[。;！!？?\n]+", txt) if s.strip()]


def hard_stop(s):
    if not BLOCK.search(s):
        return False
    if re.search(
        r"不得不退|不影响.{0,6}退|不得拒绝|不退费条款不适用|(?:并非|不是|不存在).{0,4}不退|不退(?:费)?的情况除外",
        s,
    ):
        return False
    # “资料费不退”不是“学费全不退”。按逗号分句识别不退的对象。
    for part in re.split(r"[,，:]", s):
        if BLOCK.search(part) and not re.search(FEE, part):
            if re.search(
                "不退还已|不退已|部分不退|不退费项目|不退还部分|不退还全额|不退全额|不退差价|不退还差价|不得不退|不予退还已",
                part,
            ):
                continue
            if re.search(r"(?:学费|全部款项|任何费用|所有费用|一律|全额|退费资格|放弃退费|概不退)", part):
                return True
            if re.search(FEE, s) and not re.search("缺勤|出勤|考勤|缺考|逾期|不合格|未按时", part):
                continue
            if re.search(
                r"(不退还部分|不退差价|不退还差价|不退金额|不退部分|不退还已|不退已|部分不退|不退回|不退全款|不退全额|不退还全额|不全额退|不退费项目)",
                part,
            ):
                continue
            if re.search(
                r"不(?:予|再|可|能|给|支持|接受|办理)?退(?:还|款|费)?(?:$|[\(])|无权.{0,3}退费|不享受退费|不符合退费条件",
                part,
            ):
                return True
    return False


def amount_in(text, slot):
    text = norm(text)
    label = r"(?:实付(?:金额)?|已支付|付款金额|支付金额|收款金额|交易金额)" if slot == "proof" else COST
    matches = re.findall(
        label + rf"(?:人民币|共计|为|是|:|共|=|￥|¥|RMB|CNY|\n|\(元\))*({NUM})(?![\d.%万千年月日])",
        text,
        re.I,
    )
    if not matches and slot in ("proof", "price") and not re.search(FEE, text):
        matches = re.findall(rf"[¥￥]({NUM})(?![\d.%万千])", text)
    if not matches and slot == "price" and not re.search(FEE + "|折扣|优惠|扣除|可退|每课时", text):
        matches = re.findall(rf"(?<![\d.])({NUM})元", text)
    if not matches and slot in ("price", "proof") and re.fullmatch(NUM, text.strip()):
        matches = [text.strip()]
    return set(filter(lambda x: x is not None and x > 0, (cents(n) for n in matches)))


def extract_formula(lines):
    deductions = {}
    rates = set()
    unknown = []
    full = False
    fixed_return = set()
    explicit = False
    for s in lines:
        # 金额必须紧跟项目，且上下文明确属于扣除/不退。一般报价不自动算成扣款。
        deduct = bool(re.search(r"扣|不返还|不予退|不退|另收|收取违约金|减去|减免后|退费.{0,8}[-－]", s))
        refund = bool(re.search(r"退还|退回|退费|退款|返还|可退|能退|应退|剩余.{0,6}退|退[0-9]", s))
        if re.search(r"全额退|全退|退全款|全部退还|如数退还|退还全部", s) and not re.search(
            r"不全退|不全额退|并非全退|不退全款|不退还全部|不予全额|不可全额|不支持全额|不承诺|不保证|口头|销售承诺|仅供参考|无效|不适用|不享受|不包含|不包括|不属于|最高|最多",
            s,
        ):
            full = True
        if re.search(
            r"(?:退费|退款|可退|应退).{0,10}(?:=|为|按)|扣除.+(?:余额|剩余|其余|后).{0,6}退|退还剩余|余款退|退还余额|退回余额|余款返还|扣除后退|扣除.+后(?:返还|全额|退款)|剩余.{0,6}退还|(?:实付|学费|总价).{0,5}减去",
            s,
        ):
            explicit = True
        if re.search(
            r"按原价|已(?:上|学|消耗|使用).{0,6}(?:课|时长)|每课时|按.{0,3}课时|另行核算|据实扣|实际发生|按天扣|(?:每|/)(?:节|次|天|小时|课时|月)|分段|分档|另行约定|酌情扣|视情况|不退全额|不全额退",
            s,
        ):
            unknown.append("存在按用量、分档或另行核算的条款")
        if re.search(r"出勤率|到课率|打卡率|考勤率|缺勤率|完成率", s) and re.search(
            r"(低于|超过|不足|不低于|少于|达到|[<>≤≥])\d{3,}(?![.%\d])", s
        ):
            unknown.append("比例读数异常，可能漏识别百分号，请核对原图")
        if not (deduct or refund):
            continue
        for part in re.split("[,，]", s):
            if re.search("出勤|到课|考勤|作业|打卡|缺勤|学时|完成率", part) and not re.search(
                r"(?:退还|退款|退回|退费|扣除|返还|扣款|退)\D{0,6}\d+%", part
            ):
                continue
            for m in re.finditer(rf"({NUM})%", part):
                rate = cents(m.group(1))
                pre = part[: m.start()]
                post = part[m.end() :]
                if rate is None or rate > 10000:
                    unknown.append("比例不在 0% 至 100% 内")
                    continue
                if re.search("出勤|考勤|到课|完成|缺勤|打卡|作业|听课|课时", pre[-10:]):
                    continue
                if re.search(r"(?:扣除|扣款|扣收|收取|扣|违约金|扣减).{0,12}$", pre) or re.match(
                    "作为违约金|违约金", post
                ):
                    rates.add(10000 - rate)
                elif re.search(r"(?:退还|退回|退款|退费|返还|可退|退|应退).{0,10}$", pre) or re.match(
                    "退还|返还|退款", post
                ):
                    rates.add(rate)
                else:
                    unknown.append("有比例但无法判断计费基数")
            if re.search(r"退还|退回|返还|可退|应退|退款金额|退费金额", part) and not re.search(
                r"扣|不退|不予退|[-%]", part
            ):
                fixed_return.update(
                    cents(v)
                    for v in re.findall(
                        rf"(?:退还|退回|返还|可退|应退|退款金额|退费金额)(?:人民币|为|:|¥|共)*({NUM})元",
                        part,
                    )
                )
        if not deduct:
            continue
        if re.search(r"择一|二选一|取高|取低|或扣除|或收取|两者.{0,3}高|两者.{0,3}低", s):
            unknown.append("存在互斥扣款条件，应分情景核算")
        if re.search(r"不扣|无需扣|免扣|不收取|不另收|不再扣", s):
            if len(re.findall("扣|收取", s)) > 1:
                unknown.append("同一句包含减免和扣费，需核对")
            continue
        hits = []
        for pat, rev in [
            (rf"({FEE})(?:人民币|为|:|¥|共|计|=|扣除|扣|\(元\))*({NUM})(?:元|块|(?=[,、)\n]|$))", False),
            (rf"({NUM})元(?:的)?({FEE})", True),
        ]:
            for a, b in re.findall(pat, s):
                label, v = (b, a) if rev else (a, b)
                hits.append(label)
                deductions.setdefault(label, set()).add(cents(v))
        if re.search("(?:最高|最低|最多|至少|不超过|封顶|至多).{0,10}\\d+", s):
            unknown.append("包含上限或下限，需确认适用金额")
        if not hits:
            for v in re.findall(rf"(?:扣除|扣款|扣收|扣减|另扣|扣)(?:人民币|:|¥|共计|合计)*({NUM})元", s):
                deductions.setdefault("固定扣款", set()).add(cents(v))
                hits.append("固定扣款")
        unexplained = set(re.findall(FEE, s)) - set(hits)
        if (unexplained and (hits or not re.search(r"\d+%", s))) or (
            not hits and not re.search(r"\d+%", s) and re.search(r"扣除|另扣|扣款为|扣减", s)
        ):
            unknown.append("有扣款项目未读出明确金额")
    if any(len(v) != 1 or None in v for v in deductions.values()) or None in fixed_return:
        unknown.append("同一扣费项目金额不一致或无法解析")
    if len(rates) > 1 or len(fixed_return) > 1:
        unknown.append("出现多套退费标准")
    items = [(k, next(iter(vals))) for k, vals in deductions.items() if len(vals) == 1 and None not in vals]
    if (
        (rates and items)
        or (fixed_return and (rates or items or full))
        or (full and rates and rates != {10000})
    ):
        unknown.append("有多种算法或先后顺序未确认")
    if items and full and not explicit:
        unknown.append("同时出现全退与不退项目，请确认适用情景")
    if items and not (full or explicit):
        unknown.append("只看到扣款，缺少退费基数或余额处理方式")
    return (
        items,
        next(iter(rates), None),
        next(iter(fixed_return), None),
        full,
        list(dict.fromkeys(unknown)),
    )


def analyze(data):
    raw = {k: str(data.get(k) or "").strip() for k in SLOTS}
    supplied = [k for k in SLOTS if raw[k]]
    manual = data.get("manual") or {}
    entries = [(slot, s) for slot in ("terms", "price") for s in sentences(raw[slot])]
    lines = [s for _, s in entries]
    blocks = list(dict.fromkeys(s for s in lines if hard_stop(s)))
    risks = []
    for key, pattern, title, explain, law, question in RULES:
        found = [(slot, s) for slot, s in entries if re.search(pattern, s)]
        if not found:
            continue
        if key == "block":
            found = [(slot, s) for slot, s in found if s in blocks or not re.search(FEE, s)]
            if not found:
                continue
            if all(any(re.search(rule[1], hit[1]) for rule in RULES[:8]) for hit in found):
                continue
        slot, s = max(found, key=lambda e: (e[1] in blocks, "扣" in e[1], bool(re.search(r"\d", e[1]))))
        red = s in blocks or key in ("unilateral", "penalty", "block")
        risks.append(
            dict(
                id=key,
                level="red" if red else "amber",
                title=title,
                source=SLOTS[slot],
                quote=s,
                plain=explain,
                law=law,
                ask=question,
            )
        )
    promise = next(
        (
            s
            for s in sentences(raw["chat"])
            if re.search("全退|全额退|退全|包退|无条件|一分不少|100%退|退100%|不过.{0,4}退", s)
        ),
        None,
    )
    if promise:
        clash = next(
            (
                s
                for s in lines
                if s in blocks or re.search("扣除|不退|违约金|不予退|不返还|仅退|扣收|概不|口头承诺", s)
            ),
            None,
        )
        risks.insert(
            0,
            dict(
                id="promise",
                level="red" if clash else "amber",
                title="“全退”可能另有条件" if clash else "把销售承诺写进合同",
                source="销售聊天记录" + (" / 书面条款" if clash else ""),
                quote=promise + ("\n书面：" + clash if clash else ""),
                plain="销售承诺与书面限制需要逐项对照，不能直接按全退计算。"
                if clash
                else "聊天内容可留存，但不能据此认定退费金额或排除其他条件。",
                law="498",
                ask="“全退”是指退还全部实付金额吗？能把适用条件和例外写进合同吗？",
            ),
        )
    risks.sort(key=lambda r: r["level"] != "red")
    totals = amount_in(raw["price"], "price") or amount_in(raw["terms"], "terms")
    paid = amount_in(raw["proof"], "proof")
    suggested = (
        next(iter(paid))
        if len(paid) == 1
        else next(iter(totals))
        if len(totals) == 1 and not paid
        else None
    )
    items, rate, fixed, full, issues = extract_formula(lines)
    amount = suggested
    basis = "实付金额" if paid else "按总价付清"
    warnings = []

    def override(field, maximum):
        v = manual.get(field)
        if v is None or str(v).strip() == "":
            return None
        value = cents(v)
        if value is None or value > maximum:
            raise ValueError("请检查输入的金额或比例")
        return value

    base = override("base", 10000000000)
    fee = override("fee", 10000000000)
    pct = override("pct", 10000)
    if base is not None:
        amount = base
        basis = "手动确认金额"
    elif len(paid) > 1 or len(totals) > 1 or (paid and totals and paid != totals):
        issues.append("总价与实付不一致或有多笔金额，请手动确认基数")
        amount = None
    if fee is not None or pct is not None:
        if fee is not None and pct is not None:
            raise ValueError("手动试算请只选一种算法")
        items = [("手动确认扣费", fee)] if fee is not None else []
        rate = pct
        fixed = None
        full = False
        issues = [i for i in issues if "基数" in i and "实付" in i]
        warnings.append("使用了手动试算假设，不代表机构已认可。")
    if amount is None:
        issues.append("请补充并确认实付或预计支付金额")
    if not (items or rate is not None or full or fixed is not None):
        issues.append("暂时无法确定退费金额的计算方式，请向课程顾问索取书面说明")
    if fixed is not None and amount is not None and fixed > amount:
        issues.append("退还金额大于支付基数，请核对")
    if items and amount is not None and sum(v for _, v in items) > amount:
        issues.append("扣款超过支付基数，请核对")
    eligible = None
    formula = ""
    issues = list(dict.fromkeys(issues))
    if not issues:
        if fixed is not None:
            eligible = fixed
            formula = "约定固定退还 " + yuan(fixed)
        elif rate is not None:
            eligible = (amount * rate + 5000) // 10000
            formula = f"{yuan(amount)} × {rate / 100:g}%"
        else:
            eligible = amount - sum(v for _, v in items)
            formula = yuan(amount) + "".join(" − " + yuan(v) + "（" + label + "）" for label, v in items)
            if not items:
                formula += " × 100%"
    if amount is not None and not paid and base is None:
        warnings.append("未核实实付金额，本次按已付清合同总价试算。")
    if blocks:
        warnings.append("0 元是按上述不退费条款试算的结果，不代表条款一定有效。")
    if not lines and raw["chat"]:
        warnings.append("尚未提供合同正文，无法核对聊天承诺与合同条款是否一致。")
    worst = 0 if blocks else eligible
    confidence = (
        "低"
        if not lines or eligible is None or not raw["terms"] or not re.search(r"退|返还|扣除", raw["terms"])
        else "高"
        if len(supplied) == 4 and not manual and paid and totals
        else "中"
    )
    questions = make_questions(risks, eligible, amount, blocks)
    return dict(
        amount=amount,
        basis=basis,
        eligible=eligible,
        worst=worst,
        formula=formula,
        issues=issues,
        warnings=warnings,
        blocks=blocks,
        risks=risks,
        laws=LAWS,
        questions=questions,
        confidence=confidence,
        supplied=supplied,
        manual=bool(manual),
        promise=bool(promise),
    )


def make_questions(risks, eligible, amount, blocks):
    first = next(
        (
            r
            for r in risks
            if r["id"] not in ("promise", "materials", "service", "delay", "partial", "oral")
        ),
        None,
    )
    amount_text = (
        f"如果我支付 {yuan(amount)}，没考上但符合退费条件，能退 {yuan(eligible)} 吗？"
        if eligible is not None
        else "如果我没考上，能否列明实付金额、各项扣费和最终可退金额？"
    )
    return [
        dict(
            ask=amount_text,
            sales="我们会按照合同约定办理退费。",
            reply="能告诉我对应的条款在哪一页，并按我的学费算一遍吗？",
            law="26",
        ),
        dict(
            ask=first["ask"] if first else "哪些情况不能退费？请逐项说明。",
            sales="正常上课一般不会有问题。",
            reply="请把具体要求和需要提交的证明材料写下来，方便我核对。",
            law=first["law"] if first else "496",
        ),
        dict(
            ask="能把退费条件、申请期限和到账时间写进补充协议吗？",
            sales="放心，我们聊天里有记录。",
            reply="谢谢老师。我希望把这些约定写进补充协议，签好后双方各留一份。",
            law="498",
        ),
    ]

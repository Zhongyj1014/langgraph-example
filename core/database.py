import sqlite3
import os
from datetime import datetime
from typing import Optional, Dict, List
import json

# 1. 自动定位到项目根目录下的 data 文件夹
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "memory")
DB_PATH = os.path.join(DATA_DIR, "portfolio.db")

# 确保 data 目录存在
if not os.path.exists(DATA_DIR):
    os.makedirs(DATA_DIR)


def get_connection():
    """获取数据库连接，设置 row_factory 以便用字段名访问"""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """
    初始化数据库表结构。
    如果表不存在则创建。
    """
    conn = get_connection()
    cursor = conn.cursor()

    # === 1. 分析记录表 (核心表) ===
    cursor.execute(
        """
    CREATE TABLE IF NOT EXISTS analysis_records (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        symbol TEXT NOT NULL,
        industry TEXT NOT NULL,
        analyze_date TEXT NOT NULL,
        decision TEXT NOT NULL,
        report TEXT,
        raw_data TEXT,
        status TEXT DEFAULT 'OPEN',
        open_price REAL,
        close_price REAL,
        profit REAL,
        review_notes TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """
    )

    # === 2. 规则进化表   ===
    cursor.execute(
        """
    CREATE TABLE IF NOT EXISTS rules (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        industry TEXT NOT NULL,
        rule_type TEXT NOT NULL,
        content TEXT NOT NULL,
        source_symbol TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        UNIQUE(rule_type, content)
    )
    """
    )

    # 创建索引加速查询
    cursor.execute(
        "CREATE INDEX IF NOT EXISTS idx_symbol_status ON analysis_records (symbol, status)"
    )

    conn.commit()
    conn.close()
    print(f"📦 Database initialized at: {DB_PATH}")


# 保存分析结果
def save_analysis(
    symbol: str,
    report: str,
    raw_data: str,
    price: float,
    industry: str,
    decision: str = "HOLD",
):
    """
    保存当天的分析结果。
    策略：每天每只股票只保留最新的一条分析。
    args:
        symbol: 股票代码
        report: 分析报告
        raw_data: 原始数据
        decision: 决策
        price: 价格
        industry: 行业
    """
    init_db()  # 确保表存在
    conn = get_connection()
    cursor = conn.cursor()
    today = datetime.now().strftime("%Y-%m-%d")

    # 1. 先检查今天是不是已经有记录了
    cursor.execute(
        "SELECT id FROM analysis_records WHERE symbol = ? AND analyze_date = ?",
        (symbol, today),
    )
    existing_record = cursor.fetchone()

    if existing_record:
        # 2. 如果有，就更新 (UPDATE)
        record_id = existing_record["id"]
        cursor.execute(
            """
            UPDATE analysis_records 
            SET industry = ?, decision = ?, report = ?, raw_data = ?, 
                open_price = ?, created_at = ?
            WHERE id = ?
            """,
            (industry, decision, report, raw_data, price, datetime.now(), record_id),
        )
        print(f"📝 [DB] Analysis Updated: {symbol} @ {today}")

    else:
        # 3. 如果没有，才插入 (INSERT)
        cursor.execute(
            """
            INSERT INTO analysis_records (
                symbol, industry, analyze_date, decision, report, raw_data, 
                status, open_price, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, 'PENDING', ?, ?)
            """,
            (
                symbol,
                industry,
                today,
                decision,
                report,
                raw_data,
                price,
                datetime.now(),
            ),
        )
        print(f"📝 [DB] Analysis Created: {symbol} @ {today}")

    conn.commit()
    conn.close()


# 读取最新分析结果
def get_last_analysis(symbol: str) -> Optional[Dict]:
    """
    获取某只股票最近的一次分析记录。
    用于 Coach 复盘或 Loader 初始化。
    """
    conn = get_connection()
    cursor = conn.cursor()

    # 获取最近的一条记录 (按 analyze_date 倒序)
    cursor.execute(
        """
        SELECT * FROM analysis_records 
        WHERE symbol = ? 
        ORDER BY analyze_date DESC LIMIT 1
    """,
        (symbol,),
    )

    row = cursor.fetchone()
    conn.close()

    if row:
        return dict(row)
    return None


# 添加规则
def add_rule_to_db(
    rule_type: str,
    new_rule_content: str,
    source_symbol: str = "System",
    industry: str = "GLOBAL",
    reason: str = "",
):
    """
    添加进化规则。
    策略：【追加模式】。
    如果不存该行业的规则集，则创建。
    如果已存在，则将新规则追加到 content 中 (以 JSON 列表形式存储)。

    【升级】：现在存储的是包含 reason 的字典列表。
    args:
        rule_type: 规则类型
        new_rule_content: 新规则内容
        source_symbol: 来源股票代码
        industry: 行业
        reason: 原因
    """
    init_db()
    conn = get_connection()
    cursor = conn.cursor()

    # 构建新的规则对象
    new_rule_obj = {
        "rule": new_rule_content,
        "reason": reason,
        "source": source_symbol,
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }

    try:
        # 1. 先查有没有旧数据
        cursor.execute(
            "SELECT id, content FROM rules WHERE rule_type = ? AND industry = ?",
            (rule_type, industry),
        )
        row = cursor.fetchone()

        rules_list = []

        if row:
            # 2. 如果有，解析旧 JSON
            try:
                raw_data = json.loads(row["content"])

                # 【兼容性处理】：如果旧数据是纯字符串列表，先把它转成对象列表
                if raw_data and isinstance(raw_data[0], str):
                    rules_list = [
                        {"rule": r, "reason": "Legacy Data"} for r in raw_data
                    ]
                else:
                    rules_list = raw_data

            except json.JSONDecodeError:
                # 兼容旧格式（纯文本）
                rules_list = [{"rule": row["content"], "reason": "Legacy Data"}]

            # 查重：只检查 rule 内容是否重复
            existing_rules = {r["rule"] for r in rules_list}

            if new_rule_content not in existing_rules:
                rules_list.append(new_rule_obj)

                # 更新回去
                new_json_content = json.dumps(rules_list, ensure_ascii=False)
                cursor.execute(
                    "UPDATE rules SET content = ?, created_at = ? WHERE id = ?",
                    (new_json_content, datetime.now(), row["id"]),
                )
                print(
                    f"🧬 [DB] Rule Appended: {new_rule_content[:10]}... (Total: {len(rules_list)})"
                )
            else:
                print("⚠️ [DB] Rule already exists in list, skipped.")

        else:
            # 3. 如果没有，创建新列表
            rules_list = [new_rule_obj]
            new_json_content = json.dumps(rules_list, ensure_ascii=False)

            cursor.execute(
                """
                INSERT INTO rules (rule_type, content, source_symbol, industry)
                VALUES (?, ?, ?, ?)
                """,
                (rule_type, new_json_content, source_symbol, industry),
            )
            print(f"🧬 [DB] New Rule Set Created for {industry}")

        conn.commit()

    except sqlite3.Error as e:
        print(f"⚠️ [DB] Rule Error: {e}")
    finally:
        conn.close()


# 读取规则
def load_rules_from_db(industry: str = "GLOBAL") -> Dict[str, List[str]]:
    """
    从数据库加载指定行业的规则。
    策略：严格匹配 industry，不进行跨行业合并。
    """
    init_db()
    conn = get_connection()
    cursor = conn.cursor()

    rules = {"planner_rules": [], "executor_rules": []}

    # 仅查询当前 Industry 的规则，不混入 GLOBAL
    cursor.execute(
        """
        SELECT rule_type, content FROM rules 
        WHERE industry = ?
    """,
        (industry,),
    )

    rows = cursor.fetchall()

    for row in rows:
        r_type = row["rule_type"]
        raw_content = row["content"]

        # 解析 JSON 列表
        try:
            data_list = json.loads(raw_content)
        except json.JSONDecodeError:
            data_list = [{"rule": raw_content}]  # 兼容

        # 提取规则文本
        extracted_rules = []
        if isinstance(data_list, list):
            for item in data_list:
                if isinstance(item, dict):
                    # 格式: "规则内容 (原因: xxx)"
                    # 这样可以让 LLM 看到原因，增强说服力
                    rule_text = item.get("rule", "")
                    reason = item.get("reason", "")
                    if reason:
                        rule_text += f" (原因: {reason})"
                    extracted_rules.append(rule_text)
                else:
                    extracted_rules.append(str(item))
        else:
            extracted_rules.append(str(data_list))

        if r_type == "planner":
            rules["planner_rules"].extend(extracted_rules)
        elif r_type == "executor":
            rules["executor_rules"].extend(extracted_rules)

    conn.close()
    return rules


# 测试代码
if __name__ == "__main__":
    init_db()
    # save_analysis(
    #     symbol="222222",
    #     report="1123123.5，跌幅3%",
    #     raw_data="222222.5，跌幅3%",
    #     decision="买入",
    #     price=24.5,
    #     industry="33223",
    # )
    # print(get_last_analysis("000895").get("status", ""))
    # 2. 写入两条规则
    # add_rule_to_db(
    #     rule_type="planner",
    #     new_rule_content="planner规则A",
    #     industry="计算机",
    #     reason="测试",
    #     source_symbol="222222",
    # )
    # add_rule_to_db(
    #     rule_type="executor",
    #     new_rule_content="全局规则A",
    #     industry="科学",
    #     reason="测试",
    #     source_symbol="222222",
    # )
    # add_rule_to_db("planner", "银行特定规则B", industry="SECTOR_BANK")

    # # 3. 读取验证
    # print("\n--- 读取 GLOBAL ---")
    # print(load_rules_from_db("GLOBAL"))
    # # 预期: ['全局规则A']

    # print("\n--- 读取 SECTOR_BANK ---")
    # print(load_rules_from_db("SECTOR_BANK"))
    # 预期: ['全局规则A', '银行特定规则B']

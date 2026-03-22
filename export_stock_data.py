import baostock as bs
import pandas as pd
import os

# 创建csv保存目录（确保目录存在）
csv_dir = "Quantification\\csv"
if not os.path.exists(csv_dir):
    os.makedirs(csv_dir)

### 1. 登录baostock（只登录一次）
lg = bs.login()
# 显示登录返回信息
print('login respond error_code:'+lg.error_code)
print('login respond error_msg:'+lg.error_msg)

### 2. 读取all_stock.csv（核心修复：指定GBK编码）
try:
    # 优先尝试GBK编码（中文Windows CSV默认编码），失败则尝试utf-8-sig
    stock_df = pd.read_csv(
        "Quantification\\csv\\all_stock.csv",
        encoding='gbk'  # 关键修复：替换默认的utf-8为gbk
    )
    print(f"成功读取数据：共 {len(stock_df)} 条有效股票数据")
except UnicodeDecodeError:
    # 备用编码：utf-8-sig（处理带BOM的UTF-8文件）
    stock_df = pd.read_csv(
        "Quantification\\csv\\all_stock.csv",
        encoding='utf-8-sig'
    )
    print(f"成功读取数据（UTF-8-SIG）：共 {len(stock_df)} 条有效股票数据")
except FileNotFoundError:
    print("❌ 错误：未找到all_stock.csv文件，请检查路径！")
    bs.logout()
    exit()

# 提取股票代码列（先打印列名确认，避免列名错误）
print("CSV文件列名：", stock_df.columns.tolist())
# 请根据实际列名修改（比如你的列名是 'code' 或 'stock_code' 等）
# 示例：如果列名是 'tradeStatus,code,name' 中的 'code'，则用 'code'
stock_code_col = 'code'  # 可根据实际修改
if stock_code_col not in stock_df.columns:
    print(f"❌ 错误：CSV中未找到 '{stock_code_col}' 列，请核对列名！")
    bs.logout()
    exit()

stock_codes = stock_df[stock_code_col].tolist()  # 获取所有股票代码列表

### 3. 循环处理每一个股票代码
for idx, stock_code in enumerate(stock_codes):
    # 清洗代码（去除空格、空值、非字符串内容）
    stock_code = str(stock_code).strip() if pd.notna(stock_code) else ""
    if not stock_code:  # 跳过空代码
        print(f"【跳过{idx+1}】空股票代码，忽略")
        continue
    
    print(f"\n===== 正在处理第{idx+1}/{len(stock_codes)}只股票：{stock_code} =====")
    
    ### 获取沪深A股历史K线数据
    rs = bs.query_history_k_data_plus(
        code=stock_code,
        fields="date,code,open,high,low,close,preclose,volume,amount,adjustflag,turn,tradestatus",
        start_date='', end_date='',
        frequency="d", adjustflag="3"
    )
    
    # 打印当前股票的请求结果
    print(f'[{stock_code}] 请求状态码：{rs.error_code} | 信息：{rs.error_msg}')
    
    ### 处理数据并保存
    data_list = []
    if rs.error_code == '0':  # 请求成功才处理
        while rs.next():
            data_list.append(rs.get_row_data())
        
        # 有数据才保存
        if data_list:
            result = pd.DataFrame(data_list, columns=rs.fields)
            save_path = os.path.join(csv_dir, f"{stock_code}.csv")
            # 保存时指定utf-8-sig，避免中文乱码
            result.to_csv(save_path, index=False, encoding='utf-8-sig')
            print(f"[{stock_code}] ✅ 数据已保存到：{save_path}")
        else:
            print(f"[{stock_code}] ⚠️  无可用K线数据")
    else:
        print(f"[{stock_code}] ❌ 请求失败，跳过")

### 4. 登出系统
bs.logout()
print("\n===== 所有股票处理完成 =====")
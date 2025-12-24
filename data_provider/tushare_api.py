import tushare as ts

pro = ts.pro_api()

# 或者
# pro = ts.pro_api('your token')
ts.set_token("14cc9181cbace631d219fbaaf63904fedfd98d0437661e503b4a9fb5")
df = pro.stock_company(
    exchange="SZSE",
    fields="ts_code,chairman,manager,secretary,reg_capital,setup_date,province",
)

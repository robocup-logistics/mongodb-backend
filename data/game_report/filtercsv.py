import csv
import sys
import pandas as pd
import ast

csv.field_size_limit(sys.maxsize)

df = pd.read_csv(
    'game_report_2024_12_10_21_55_01.csv',
    sep='|',
    engine='python'
)

df = df[df['agent_task_history'].str.len() > 2]

df['gamestate.game_time'] = pd.to_numeric(df['gamestate.game_time'], errors='coerce')
df = df[df['gamestate.game_time'] >= 1000]

df['gamestate.points'] = df['gamestate.points'].apply(ast.literal_eval)

df['total.points'] = df['gamestate.points'].apply(sum)

df = df[df['total.points'] >= 100]

df.to_csv("game_report_filtered.csv", index=False)




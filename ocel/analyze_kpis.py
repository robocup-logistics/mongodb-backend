from pymongo import MongoClient
from pandas import json_normalize
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from scipy import stats
import os
from dotenv import load_dotenv

load_dotenv()

KPI_MAPPING = {
    "performance.score": "Game Score",

    "performance.overall_efficiency": "Efficiency",
    "performance.delivery_success_rate": "Success Rate",

    "performance.average_velocity.mean_speed": "Velocity (m/s)",
    "robots.distances.sum_of_distances": "Total Distance (m)",
    "robots.distances.average_distance": "Avg Distance between Machines (m)",

    "performance.task_ratios.move_ratio": "Move %",
    "performance.task_ratios.retrieve_to_deliver_ratio": "Del/Ret",

    "machines.visit_distribution_cv": "Machine Visit CV",
    "machines.station_visits.sum": "Total Station Visits",
    
    "machines.by_count.utilization": "Util. (Count-Based)",
    "machines.by_duration.utilization": "Util. (Time-Based)",

    "orders.summary.mean_duration_seconds": "Avg Order Duration (s)",
    "orders.summary.total_completed": "Orders Completed",
    "orders.summary.total_open": "Orders Open (Unfinished)",
    "orders.summary.total_started": "Orders Started"
}

def connect_to_mongo():
    db_url = os.getenv("DB_URL")
    db_name = os.getenv("DB_NAME")
    
    if not db_url:
        raise ValueError("DB_URL environment variable is not set. Please set it in your .env file.")
    if not db_name:
        raise ValueError("DB_NAME environment variable is not set. Please set it in your .env file.")
    
    client = MongoClient(db_url)
    db = client[db_name]
    return db

def load_and_clean_data(db):
    docs = list(db["game_kpis"].find({}))
    if not docs: return pd.DataFrame()
    
    df_raw = json_normalize(docs)
    
    if 'performance.score' not in df_raw.columns and 'performance.delivery_success_rate.points' in df_raw.columns:
        df_raw['performance.score'] = df_raw['performance.delivery_success_rate.points']

    df_clean = pd.DataFrame()
    for json_path, nice_name in KPI_MAPPING.items():
        if json_path in df_raw.columns:
            df_clean[nice_name] = pd.to_numeric(df_raw[json_path], errors='coerce')
        else:
            print(f"Spalte fehlt: {json_path}")

    return df_clean.dropna(subset=['Game Score'])

def plot_heatmap(df):
    plt.figure(figsize=(14, 12))
    sns.set_theme(style="white")
    
    corr = df.corr()
    
    if "Game Score" in corr.columns:
        sorted_idx = corr.sort_values(by="Game Score", ascending=False).index
        corr = corr.loc[sorted_idx, sorted_idx]

    mask = np.triu(np.ones_like(corr, dtype=bool))

    sns.heatmap(corr, mask=mask, annot=True, fmt=".2f", cmap='coolwarm_r',
                vmin=-1, vmax=1, center=0, square=True, linewidths=.5,
                cbar_kws={"shrink": .5})

    plt.title("Master Correlation Matrix: What Drives the Score?", fontsize=16)
    plt.xticks(rotation=45, ha='right')
    
    if not os.path.exists("plots_master"): os.makedirs("plots_master")
    plt.savefig("plots_master/00_Heatmap_Overview.png", dpi=300, bbox_inches='tight')
    plt.close()

def add_stats_box(ax, x, y):
    """Berechnet Steigung & R² für die Einzelplots"""
    mask = ~np.isnan(x) & ~np.isnan(y)
    if len(x[mask]) < 2: return
    
    slope, intercept, r, p, err = stats.linregress(x[mask], y[mask])
    
    text = (f"Slope: {slope:.2f}\n"
            f"R²: {r**2:.2f}\n"
            f"p: {p:.4f}")
    
    ax.text(0.95, 0.95, text, transform=ax.transAxes, 
            verticalalignment='top', horizontalalignment='right',
            bbox=dict(boxstyle='round', facecolor='white', alpha=0.9))

def plot_all_scatters(df):
    sns.set_theme(style="whitegrid", context="paper", font_scale=1.1)
    
    metrics = [col for col in df.columns if col != "Game Score"]
    
    print(f"🚀 Generiere {len(metrics)} Detail-Plots...")
    
    for metric in metrics:
        plt.figure(figsize=(7, 6))
        
        ax = sns.regplot(data=df, x=metric, y="Game Score", 
                         scatter_kws={'alpha':0.5}, line_kws={'color':'#e74c3c'})
        
        add_stats_box(ax, df[metric], df["Game Score"])
        
        plt.title(f"Impact Analysis: {metric}")
        
        safe_name = metric.replace(" ", "_").replace("/", "_").replace(".", "").replace("(", "").replace(")", "")
        plt.savefig(f"plots_master/Scatter_{safe_name}.png", dpi=150, bbox_inches='tight')
        plt.close()
        print(f"   -> Plot gespeichert: Scatter_{safe_name}.png")

def plot_pair_with_stats(df, x_col, y_col, fname):
    import matplotlib.pyplot as plt
    import seaborn as sns
    sns.set_theme(style="whitegrid")
    plt.figure(figsize=(6, 5))
    ax = sns.scatterplot(data=df, x=x_col, y=y_col)
    sns.regplot(data=df, x=x_col, y=y_col, scatter=False, color="red", ci=None, ax=ax)
    add_stats_box(ax, df[x_col].values, df[y_col].values)
    plt.tight_layout()
    plt.savefig(f"plots_master/{fname}.png", dpi=300)
    plt.close()



if __name__ == "__main__":
    db = connect_to_mongo()
    df = load_and_clean_data(db)
    
    if not df.empty:
        plot_heatmap(df)
        plot_all_scatters(df)
        plot_pair_with_stats(
            df,
            "Avg Distance between Machines (m)",
            "Total Distance (m)",
            "scatter_avg_vs_total_distance"
        )

        print("\n🎉 Done! Im Ordner 'plots_master/' sind die Grafiken.")
    else:
        print("Keine Daten.")
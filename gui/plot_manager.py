import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
import matplotlib as mpl
import numpy as np
from typing import Optional, List, Dict, Any
import io
import platform

CHINESE_FONTS = []

def setup_chinese_font():
    global CHINESE_FONTS
    
    system = platform.system()
    
    font_candidates = []
    
    if system == 'Windows':
        font_candidates = [
            'SimHei',
            'Microsoft YaHei',
            'Microsoft YaHei UI',
            'SimSun',
            'NSimSun',
            'FangSong',
            'KaiTi',
            'Arial Unicode MS',
            'Source Han Sans SC',
        ]
    elif system == 'Darwin':
        font_candidates = [
            'Heiti TC',
            'Heiti SC',
            'PingFang SC',
            'PingFang TC',
            'STHeiti',
            'STSong',
            'Arial Unicode MS',
            'Source Han Sans SC',
        ]
    else:
        font_candidates = [
            'WenQuanYi Micro Hei',
            'WenQuanYi Zen Hei',
            'Noto Sans CJK SC',
            'Noto Sans CJK TC',
            'Source Han Sans SC',
            'Source Han Sans TC',
            'AR PL UMing CN',
            'AR PL UKai CN',
        ]
    
    available_fonts = [f.name for f in fm.fontManager.ttflist]
    
    CHINESE_FONTS = []
    for font in font_candidates:
        if font in available_fonts:
            CHINESE_FONTS.append(font)
    
    if CHINESE_FONTS:
        plt.rcParams['font.sans-serif'] = CHINESE_FONTS + plt.rcParams['font.sans-serif']
        plt.rcParams['font.family'] = 'sans-serif'
    else:
        print("Warning: No Chinese font found. Chinese text may not display correctly.")
    
    plt.rcParams['axes.unicode_minus'] = False
    
    return CHINESE_FONTS

setup_chinese_font()

from GGanalysis.distribution_1d import FiniteDist
from GGanalysis.gacha_plot import DrawDistribution, QuantileFunction

def apply_chinese_font():
    if CHINESE_FONTS:
        plt.rcParams['font.sans-serif'] = CHINESE_FONTS + plt.rcParams['font.sans-serif']
        plt.rcParams['font.family'] = 'sans-serif'
    plt.rcParams['axes.unicode_minus'] = False

class PlotManager:
    def __init__(self):
        self.figsize = (10, 6)
        self.dpi = 100
    
    def plot_distribution(self, 
                          dist: FiniteDist, 
                          title: str = '抽数分布',
                          item_name: str = '道具',
                          max_pull: Optional[int] = None,
                          plot_type: str = 'pmf') -> io.BytesIO:
        apply_chinese_font()
        
        if max_pull is None:
            max_pull = min(len(dist) - 1, 500)
        
        fig, ax = plt.subplots(figsize=self.figsize, dpi=self.dpi)
        
        if plot_type == 'pmf':
            self._plot_pmf(ax, dist, max_pull, title, item_name)
        elif plot_type == 'cdf':
            self._plot_cdf(ax, dist, max_pull, title, item_name)
        elif plot_type == 'both':
            fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10, 10), dpi=self.dpi)
            self._plot_pmf(ax1, dist, max_pull, f"{title} - 概率分布", item_name)
            self._plot_cdf(ax2, dist, max_pull, f"{title} - 累积分布", item_name)
        
        plt.tight_layout()
        
        buf = io.BytesIO()
        fig.savefig(buf, format='png', dpi=self.dpi, bbox_inches='tight')
        buf.seek(0)
        plt.close(fig)
        
        return buf
    
    def _plot_pmf(self, ax, dist: FiniteDist, max_pull: int, title: str, item_name: str):
        x = np.arange(1, max_pull + 1)
        y = dist.dist[1:max_pull + 1]
        
        if max_pull <= 200:
            ax.bar(x, y, width=0.8, alpha=0.7, color='#1f77b4')
        else:
            ax.plot(x, y, color='#1f77b4', linewidth=2)
            ax.fill_between(x, y, alpha=0.3, color='#1f77b4')
        
        ax.set_title(title, fontsize=14, fontweight='bold')
        ax.set_xlabel('抽数', fontsize=12)
        ax.set_ylabel('概率', fontsize=12)
        ax.grid(True, alpha=0.3)
        
        exp = dist.exp
        var = dist.var
        
        if not np.isnan(exp) and not np.isnan(var):
            exp_text = f'期望: {exp:.2f}抽\n方差: {var:.2f}\n标准差: {np.sqrt(var):.2f}'
            ax.text(0.95, 0.95, exp_text, transform=ax.transAxes,
                    verticalalignment='top', horizontalalignment='right',
                    bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5),
                    fontsize=10)
        
        peak_pos = np.argmax(y) + 1
        peak_val = np.max(y)
        ax.annotate(f'峰值: {peak_pos}抽\n概率: {peak_val:.4f}',
                    xy=(peak_pos, peak_val), xytext=(peak_pos + 20, peak_val),
                    arrowprops=dict(facecolor='black', shrink=0.05, width=1, headwidth=5),
                    fontsize=9)
        
        quantiles = [0.1, 0.25, 0.5, 0.75, 0.9, 0.99]
        cdf = dist.cdf
        for q in quantiles:
            pos = np.searchsorted(cdf, q, side='left')
            if pos <= max_pull:
                ax.axvline(x=pos, color='r', linestyle='--', alpha=0.3)
                ax.text(pos, ax.get_ylim()[1] * 0.9, f'{int(q*100)}%\n{pos}抽',
                        fontsize=8, ha='center', va='top', color='red',
                        bbox=dict(facecolor='white', alpha=0.7, pad=1))
    
    def _plot_cdf(self, ax, dist: FiniteDist, max_pull: int, title: str, item_name: str):
        cdf = dist.cdf[:max_pull + 1]
        x = np.arange(len(cdf))
        
        ax.step(x, cdf, where='post', color='#2ca02c', linewidth=2)
        ax.fill_between(x, cdf, step='post', alpha=0.3, color='#2ca02c')
        
        ax.set_title(title, fontsize=14, fontweight='bold')
        ax.set_xlabel('抽数', fontsize=12)
        ax.set_ylabel('累积概率', fontsize=12)
        ax.set_ylim(0, 1.05)
        ax.grid(True, alpha=0.3)
        
        ax.set_yticks(np.arange(0, 1.01, 0.1))
        ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda y, _: f'{int(y*100)}%'))
        
        quantiles = [0.1, 0.25, 0.5, 0.75, 0.9, 0.99]
        for q in quantiles:
            pos = np.searchsorted(cdf, q, side='left')
            if pos <= max_pull:
                ax.axhline(y=q, color='r', linestyle=':', alpha=0.5)
                ax.axvline(x=pos, color='r', linestyle=':', alpha=0.5)
                ax.scatter([pos], [q], color='red', s=50, zorder=5)
                ax.annotate(f'{pos}抽', xy=(pos, q), xytext=(pos + 10, q + 0.02),
                            fontsize=9, color='red',
                            bbox=dict(facecolor='white', alpha=0.7))
        
        if not np.isnan(dist.exp):
            ax.axvline(x=dist.exp, color='orange', linestyle='--', linewidth=2, alpha=0.7)
            ax.text(dist.exp, 0.5, f'期望: {dist.exp:.1f}抽', rotation=90,
                    va='center', ha='right', fontsize=10, color='orange',
                    bbox=dict(facecolor='white', alpha=0.7))
    
    def plot_comparison(self,
                        distributions: List[FiniteDist],
                        labels: List[str],
                        title: str = '多模型对比',
                        max_pull: Optional[int] = None,
                        plot_type: str = 'pmf') -> io.BytesIO:
        apply_chinese_font()
        
        if len(distributions) != len(labels):
            raise ValueError("Number of distributions must match number of labels")
        
        if max_pull is None:
            max_pull = min(max(len(d) - 1 for d in distributions), 500)
        
        colors = plt.cm.tab10(np.linspace(0, 1, len(distributions)))
        
        fig, ax = plt.subplots(figsize=self.figsize, dpi=self.dpi)
        
        if plot_type == 'pmf':
            for i, (dist, label) in enumerate(zip(distributions, labels)):
                x = np.arange(1, max_pull + 1)
                y = dist.dist[1:max_pull + 1]
                if len(y) < len(x):
                    y = np.pad(y, (0, len(x) - len(y)))
                
                ax.plot(x, y, color=colors[i], label=label, linewidth=2, alpha=0.8)
                ax.fill_between(x, y, alpha=0.2, color=colors[i])
        
        elif plot_type == 'cdf':
            for i, (dist, label) in enumerate(zip(distributions, labels)):
                cdf = dist.cdf[:max_pull + 1]
                x = np.arange(len(cdf))
                ax.step(x, cdf, where='post', color=colors[i], label=label, linewidth=2, alpha=0.8)
        
        ax.set_title(title, fontsize=14, fontweight='bold')
        ax.set_xlabel('抽数', fontsize=12)
        ax.set_ylabel('概率' if plot_type == 'pmf' else '累积概率', fontsize=12)
        ax.grid(True, alpha=0.3)
        ax.legend(loc='best', fontsize=10)
        
        if plot_type == 'cdf':
            ax.set_ylim(0, 1.05)
            ax.set_yticks(np.arange(0, 1.01, 0.1))
            ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda y, _: f'{int(y*100)}%'))
        
        stats_text = "统计信息:\n"
        for i, (dist, label) in enumerate(zip(distributions, labels)):
            if not np.isnan(dist.exp):
                stats_text += f"\n{label}:\n  期望: {dist.exp:.2f}抽\n  标准差: {np.sqrt(dist.var):.2f}\n"
        
        ax.text(1.02, 0.98, stats_text, transform=ax.transAxes,
                verticalalignment='top', horizontalalignment='left',
                bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5),
                fontsize=9)
        
        plt.tight_layout()
        
        buf = io.BytesIO()
        fig.savefig(buf, format='png', dpi=self.dpi, bbox_inches='tight')
        buf.seek(0)
        plt.close(fig)
        
        return buf
    
    def plot_quantile_function(self,
                               dist_list: List[FiniteDist],
                               title: str = '分位函数图',
                               item_name: str = '道具',
                               max_pull: Optional[int] = None) -> io.BytesIO:
        apply_chinese_font()
        
        if max_pull is None:
            max_pull = min(max(len(d) - 1 for d in dist_list), 800)
        
        quantile_pos = [0.1, 0.25, 0.5, 0.75, 0.9, 0.99]
        
        fig, ax = plt.subplots(figsize=self.figsize, dpi=self.dpi)
        
        colors = plt.cm.viridis(np.linspace(0.3, 0.9, len(dist_list)))
        
        for i, dist in enumerate(dist_list):
            cdf = dist.cdf[:max_pull + 1]
            x = cdf
            y = np.arange(len(cdf))
            
            ax.plot(x, y, color=colors[i], linewidth=2, label=f'{i+1}个{item_name}')
            
            for q in quantile_pos:
                pos = np.searchsorted(cdf, q, side='left')
                if pos <= max_pull:
                    ax.scatter([q], [pos], color=colors[i], s=30, zorder=5)
        
        ax.set_title(title, fontsize=14, fontweight='bold')
        ax.set_xlabel('获取概率', fontsize=12)
        ax.set_ylabel('投入抽数', fontsize=12)
        ax.grid(True, alpha=0.3)
        ax.legend(loc='upper left', fontsize=10)
        
        ax.set_xlim(-0.05, 1.05)
        ax.set_xticks(np.arange(0, 1.01, 0.1))
        ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: f'{int(x*100)}%'))
        
        plt.tight_layout()
        
        buf = io.BytesIO()
        fig.savefig(buf, format='png', dpi=self.dpi, bbox_inches='tight')
        buf.seek(0)
        plt.close(fig)
        
        return buf

_plot_manager_instance = None

def get_plot_manager() -> PlotManager:
    global _plot_manager_instance
    if _plot_manager_instance is None:
        _plot_manager_instance = PlotManager()
    return _plot_manager_instance

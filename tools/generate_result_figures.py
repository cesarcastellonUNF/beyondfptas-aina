# SPDX-License-Identifier: GPL-3.0-or-later
# See LICENSE and LICENSING.md for terms and scope.
"""Create standalone numerical figures from the recomputed AINA CSV files."""
from pathlib import Path
import argparse
import csv
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--results',type=Path,required=True)
p.add_argument('--out',type=Path,required=True)
a=p.parse_args()
if a.out.exists() and any(a.out.iterdir()):p.error('Output must be new or empty')
a.out.mkdir(parents=True,exist_ok=True)
def read(name):
    with (a.results/(name+'.csv')).open() as f:return list(csv.DictReader(f))
def save(fig,name):
    fig.tight_layout()
    for suffix in ('png','pdf'):fig.savefig(a.out/(name+'.'+suffix),dpi=180)
    plt.close(fig)

fig,ax=plt.subplots(figsize=(7.2,4.4))
for row in read('main_results'):
    x,y=float(row['exposure_mean']),float(row['reward_mean'])
    ax.errorbar(x,y,xerr=[[x-float(row['exposure_ci95_low'])],[float(row['exposure_ci95_high'])-x]],
                yerr=[[y-float(row['reward_ci95_low'])],[float(row['reward_ci95_high'])-y]],
                fmt='o',color='#215e91' if row['red']=='B_lineAgent' else '#a34b20',capsize=3)
    ax.annotate(('B-line' if row['red']=='B_lineAgent' else 'Meander')+' '+row['cap'],(x,y),
                xytext=(5,6),textcoords='offset points',fontsize=9)
ax.axvline(0,color='gray',linestyle='--');ax.grid(alpha=.2)
ax.set(xlabel='Exposure change (host-turns; lower is better)',ylabel='Reward gain (higher is better)',
       title='Frozen policy minus reactive baseline; pointwise 95% intervals')
save(fig,'joint_outcomes')

row=next(r for r in read('reward_components') if r['red']=='RedMeanderAgent' and r['cap']=='8')
fig,ax=plt.subplots(figsize=(6.7,2.8))
action=float(row['saving_action_loss']);conf=float(row['saving_confidentiality_loss'])
ax.barh(['Meander, cap 8'],[action],label='Action-cost savings',color='#215e91')
ax.barh(['Meander, cap 8'],[conf],left=[action],label='Confidentiality savings',color='#dda247')
ax.set(xlabel='Mean reward gain (points)');ax.legend(loc='lower center',bbox_to_anchor=(.5,1),ncol=2)
save(fig,'reward_decomposition')

rows=read('reward_reweighting');fig,ax=plt.subplots(figsize=(6.5,4))
ax.plot([float(r['weight']) for r in rows],[float(r['reward_gain']) for r in rows],'o-',color='#215e91')
ax.axvline(1,color='gray',linestyle='--');ax.grid(alpha=.2)
ax.set(xlabel='Action-cost weight w',ylabel='Mean reward gain',title='Meander, cap 8: fixed-trajectory reweighting')
save(fig,'action_weight_sensitivity')

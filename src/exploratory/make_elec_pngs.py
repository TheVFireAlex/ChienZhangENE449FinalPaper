import gcam_utilities
import matplotlib.pyplot as plt
import pandas as pd

if __name__ == "__main__":
    conn = gcam_utilities.get_db_connection("8.2")
    # compute share of electricity generated in 2050 for each state, and also graph relative changes (increases above, decreases below) relative to S4
    elec_df_S5 = gcam_utilities.get_query_df(conn, "elec gen by tech, state generation sectors v2", scenarios="GCAM-usa_NZ2050-ROW_BAU 2026-24-11T22:05:52+19:00", regions=gcam_utilities.STATES_GROUP, print_df_info=True)
    elec_df_S4 = gcam_utilities.get_query_df(conn, "elec gen by tech, state generation sectors v2", scenarios="GCAM-usa_ref 2026-24-11T20:38:11+19:00", regions=gcam_utilities.STATES_GROUP, print_df_info=True)
    # categorize each by state, subsector, and if there is CCS
    elec_df_S5['CCS'] = elec_df_S5['technology'].str.contains("ccs", case=False)
    elec_df_S4['CCS'] = elec_df_S4['technology'].str.contains("ccs", case=False)
    elec_df_S5 = elec_df_S5.groupby(['region', 'subsector', 'CCS'])['value'].sum().reset_index()
    elec_df_S4 = elec_df_S4.groupby(['region', 'subsector', 'CCS'])['value'].sum().reset_index()
    # pivot each to index by region
    elec_df_S5_pivot = elec_df_S5.pivot_table(index='region', columns=['subsector', 'CCS'], values='value', fill_value=0)
    elec_df_S4_pivot = elec_df_S4.pivot_table(index='region', columns=['subsector', 'CCS'], values='value', fill_value=0)
    # plot stacked chart of S5 only as percentage
    elec_df_S5_pivot_percent = elec_df_S5_pivot.div(elec_df_S5_pivot.sum(axis=1), axis=0)
    elec_df_S5_pivot_percent.plot(kind='bar', stacked=True, figsize=(10, 6))
    plt.title("Electricity Generation by Subsector and CCS in 2050 (S5 scenario)")
    plt.ylabel("Percentage of Total Generation")
    plt.xlabel("State")
    plt.legend(title="Subsector and CCS", bbox_to_anchor=(1.05, 1), loc='upper left')
    plt.tight_layout()
    plt.savefig("/scratch/network/mc7656/GCAM/final/analysis/elec_gen_by_subsector_ccs_2050_S5.png")
    plt.close()

    # compute relative changes between S5 and S4
    elec_df_changes = elec_df_S5_pivot.subtract(elec_df_S4_pivot, fill_value=0)
    # plot stacked chart of changes, with positive above and negative below, but normalized so each state is readable vertically
    elec_df_changes_percent = elec_df_changes.div(elec_df_S4_pivot.sum(axis=1), axis=0)
    elec_df_changes_percent.plot(kind='bar', stacked=True, figsize=(10, 6))
    plt.title("Relative Changes in Electricity Generation by Subsector and CCS in 2050 (S5 vs S4)")
    plt.ylabel("Relative Change (S5 - S4) / S4 Total Generation")
    plt.xlabel("State")
    plt.legend(title="Subsector and CCS", bbox_to_anchor=(1.05, 1), loc='upper left')
    plt.tight_layout()
    plt.savefig("/scratch/network/mc7656/GCAM/final/analysis/elec_gen_relative_changes_by_subsector_ccs_2050_S5_vs_S4.png")
    plt.close()


    # now do the same but with renewables and non-renewables CCS, non-renewables non-CCS aggregated (there is no renewable with CCS)
    elec_df_S5['Renewable'] = elec_df_S5['subsector'].isin(['solar', 'wind', 'hydro'])
    elec_df_S4['Renewable'] = elec_df_S4['subsector'].isin(['solar', 'wind', 'hydro'])
    elec_df_S5_agg = elec_df_S5.groupby(['region', 'Renewable', 'CCS'])['value'].sum().reset_index()
    elec_df_S4_agg = elec_df_S4.groupby(['region', 'Renewable', 'CCS'])['value'].sum().reset_index()
    elec_df_S5_agg_pivot = elec_df_S5_agg.pivot_table(index='region', columns=['Renewable', 'CCS'], values='value', fill_value=0)
    elec_df_S4_agg_pivot = elec_df_S4_agg.pivot_table(index='region', columns=['Renewable', 'CCS'], values='value', fill_value=0)
    # plot stacked chart of S5 only as percentage
    elec_df_S5_agg_pivot_percent = elec_df_S5_agg_pivot.div(elec_df_S5_agg_pivot.sum(axis=1), axis=0)
    elec_df_S5_agg_pivot_percent.plot(kind='bar', stacked=True, figsize=(10, 6))
    plt.title("Electricity Generation by Renewable and CCS in 2050 (S5 scenario)")
    plt.ylabel("Percentage of Total Generation")
    plt.xlabel("State")
    # update legend labels to be more readable
    new_labels = []
    for label in elec_df_S5_agg_pivot_percent.columns:
        if label[0] == True:
            new_labels.append("Renewable")
        elif label[1] == True:
            new_labels.append("Non-Renewable with CCS")
        else:
            new_labels.append("Non-Renewable without CCS")
    plt.legend(new_labels, title="Renewable and CCS", bbox_to_anchor=(1.05, 1), loc='upper left')
    plt.tight_layout()
    plt.savefig("/scratch/network/mc7656/GCAM/final/analysis/elec_gen_by_renewable_ccs_2050_S5.png")
    plt.close()

    elec_df_agg_changes = elec_df_S5_agg_pivot.subtract(elec_df_S4_agg_pivot, fill_value=0)
    elec_df_agg_changes_percent = elec_df_agg_changes.div(elec_df_S4_agg_pivot.sum(axis=1), axis=0)
    elec_df_agg_changes_percent.plot(kind='bar', stacked=True, figsize=(10, 6))
    plt.title("Relative Changes in Electricity Generation by Renewable and CCS in 2050 (S5 vs S4)")
    plt.ylabel("Relative Change (S5 - S4) / S4 Total Generation")
    plt.xlabel("State")
    plt.legend(new_labels, title="Renewable and CCS", bbox_to_anchor=(1.05, 1), loc='upper left')
    plt.tight_layout()
    plt.savefig("/scratch/network/mc7656/GCAM/final/analysis/elec_gen_relative_changes_by_renewable_ccs_2050_S5_vs_S4.png")


    # finally, plot reductions in total generation from S4 to S5, as a percentage of S4 generation
    elec_df_total_S5 = elec_df_S5.groupby(['region'])['value'].sum().reset_index()
    elec_df_total_S4 = elec_df_S4.groupby(['region'])['value'].sum().reset_index()
    elec_df_total_changes = elec_df_total_S5.merge(elec_df_total_S4, on='region', suffixes=('_S5', '_S4'))
    elec_df_total_changes['relative_change'] = (elec_df_total_changes['value_S5'] - elec_df_total_changes['value_S4'])
    elec_df_total_changes['relative_change_percent'] = elec_df_total_changes['relative_change'] / elec_df_total_changes['value_S4']
    elec_df_total_changes.plot(x='region', y='relative_change_percent', kind='bar', figsize=(10, 6))
    plt.title("Relative Changes in Total Electricity Generation in 2050 (S5 vs S4)")
    plt.ylabel("Relative Change (S5 - S4) / S4 Total Generation")
    plt.xlabel("State")
    plt.tight_layout()
    plt.savefig("/scratch/network/mc7656/GCAM/final/analysis/elec_gen_relative_changes_total_2050_S5_vs_S4.png")
    plt.close()
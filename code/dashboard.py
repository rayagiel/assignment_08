"""
dashboard.py — Salt City: Where Should We Open Next?

    streamlit run code/dashboard.py

Four tabs, each answering one of the owner's questions. The page only assembles:
every table comes from the saltcity package and every chart from charts.py.
"""
import streamlit as st
from streamlit_folium import st_folium

from pipeline import run
from saltcity import (
    REASONS,
    busy_table,
    close,
    demand_by_zip,
    make_choropleth,
    make_heatmap,
    make_shop_map,
    make_trend,
    make_violin,
    members_by_zip,
    monthly_sales,
    reason_table,
    site_scores,
)

st.set_page_config(page_title="Salt City: Where Should We Open Next?", layout="wide")
st.title("Salt City: Where Should We Open Next?")

data = run()
shops, zips, customers = data["shops"], data["zips"], data["customers"]
orders, visits = data["orders"], data["visits"]
our_shops = shops.loc[shops["kind"] == "ours", "shop"].tolist()

# The heading, the data, the tabs, and the When we're busy and Where we are tabs are
# provided. You write the other two tabs: Why they come (step 4) and Where to open
# next (step 6). The tests (pytest tests/test_pipeline.py -k dashboard) check them.
#
# Only the open tab runs (on_change="rerun"), so a picker on one tab never redraws
# the others' charts. That is why each tab's code sits under `if <tab>.open:`.
busy, why, where, next_shop = st.tabs(
    ["When we're busy", "Why they come", "Where we are", "Where to open next"],
    key="tab", on_change="rerun")

# 3. WHEN WE'RE BUSY  (provided)
if busy.open:
    with busy:
        choice = st.selectbox("Shop", ["All shops"] + our_shops, key="busy_shop")
        shop = None if choice == "All shops" else choice
        fig = make_heatmap(busy_table(orders, shop),
                           f"Orders by day and hour: {choice}")
        st.pyplot(fig)
        close(fig)
        left, right = st.columns(2)
        with left:
            st.plotly_chart(make_trend(monthly_sales(orders)))
        with right:
            fig = make_violin(orders)
            st.pyplot(fig)
            close(fig)

# 4. WHY THEY COME  — you write this tab.
#    a. choice <- st.selectbox("Shop", ["All shops"] + our_shops, key="why_shop"),
#       just like When we're busy. shown <- the visits at that shop (or all of them).
#    b. One st.metric per reason, in settings.REASONS order: how many of `shown`
#       got it (value_counts(), then .reindex(REASONS, fill_value=0) so a reason
#       with no visits still shows 0), side by side in st.columns.
#    c. make_heatmap(reason_table(visits, the shop or None), a title naming the
#       choice) — your classifier's eye test. st.pyplot(fig), then close(fig).
#    d. Two columns, the same charts as When we're busy but broken down by reason,
#       for the visits in `shown`: make_trend(monthly_sales(shown, "reason"),
#       "reason", "orders") with st.plotly_chart, and make_violin(shown, "reason")
#       with st.pyplot (and close).
if why.open:
    with why:
        st.info("Why they come: your tab goes here.")
        # 4a
        choice = st.selectbox("Shop", ["ALL Shops"] + our_shops, key="why_shop")
        shop = None if choice == "All shops" else choice
        shown = visits if shop is None else visits[visits["shop"] == shop]
        # 4b
        col1, col2, col3, col4, col5 = st.columns(5)
        with col1:
            st.metric(label=REASONS[0], value=shown["reason"].value_counts()
                      .reindex(REASONS, fill_value=0)[REASONS[0]])
        with col2:
            st.metric(label=REASONS[1], value=shown["reason"].value_counts()
                      .reindex(REASONS, fill_value=0)[REASONS[1]])
        with col3:
            st.metric(label=REASONS[2], value=shown["reason"].value_counts()
                      .reindex(REASONS, fill_value=0)[REASONS[2]])
        with col4:
            st.metric(label=REASONS[3], value=shown["reason"].value_counts()
                      .reindex(REASONS, fill_value=0)[REASONS[3]])
        with col5:
            st.metric(label=REASONS[4], value=shown["reason"].value_counts()
                      .reindex(REASONS, fill_value=0)[REASONS[4]])
        # 4c
        fig = make_heatmap(reason_table(visits, shop), f"Reason Table for {choice}")
        st.pyplot(fig)
        close(fig)
        # 4d
        col5, col6 = st.columns(2)
        with col5:
            st.plotly_chart(make_trend(monthly_sales(shown, "reason"), "reason",
            "orders"))
        with col6:
            st.plotly_chart(make_violin(shown, "reason"))
            st.pyplot(fig)
            close(fig)
# 5. WHERE WE ARE  (provided)
if where.open:
    with where:
        st_folium(make_shop_map(shops, orders), height=500, use_container_width=True,
                  returned_objects=[], key="shops")

# 6. WHERE TO OPEN NEXT  — you write this tab.
#    a. Two columns, two choropleths with the shops on top (make_choropleth(...,
#       shops)): members_by_zip(customers) colored by "members" — "Where members
#       live"; demand <- demand_by_zip(visits), colored by "visits" — "Where
#       members are when they buy".
#    b. scores <- site_scores(demand, zips, shops) (provided); a third choropleth
#       colored by "score".
#    c. winner <- the first row of scores. st.success naming its ZIP, its visits and
#       how far the nearest Salt City shop is (ours_km).
#    d. st.dataframe of the top 10 scores (hide_index=True).
if next_shop.open:
    with next_shop:
        st.info("Where to open next: your tab goes here.")
        # 6a
        members = members_by_zip(customers)
        demand = demand_by_zip(visits)
        col7, col8 = st.columns(2)
        with col7:
            st.plotly_chart(make_choropleth(zips, members, "members",
            "Where Members Live", shops), use_container_width=True,
            key="members")
        with col8:
            st.plotly_chart(make_choropleth(zips, demand, "visits",
                                            "Where Members Are When They Buy", shops),
                                            use_container_width=True,
                                            key="demand")
        # 6b
        scores = site_scores(demand, zips, shops)
        st.plotly_chart(make_choropleth(zips, scores, "visits",
                                        "Where to Open Next", shops),
                                        use_container_width=True,
                                        key="scores")
        # 6c
        winner = scores.iloc[0]
        st.success(
            f"Best ZIP to open next: {winner['zip']} with {winner['visits']} visits "
            f"and {winner['ours_km']} km to the nearest Salt City shop"
        )
        # 6d
        st.dataframe(scores.head(10), hide_index=True)

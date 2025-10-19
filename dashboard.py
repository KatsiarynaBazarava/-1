import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import folium
from streamlit_folium import st_folium

# Настройка страницы
st.set_page_config(
    page_title="📊 Анализ CRM данных",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Загрузка данных
@st.cache_data
def load_data():
    """Загружает и подготавливает данные"""
    try:
        # Загружаем данные
        contacts_df = pd.read_excel("Contacts (Done).xlsx")
        calls_df = pd.read_excel("Calls (Done).xlsx")
        deals_df = pd.read_excel("Deals (Done).xlsx")
        spend_df = pd.read_excel("Spend (Done).xlsx")
        
        # Очистка данных (как в вашем коде)
        # Contacts
        contacts_df = contacts_df.drop_duplicates()
        contacts_df = contacts_df.rename(columns={"Id":"Client_id"})
        contacts_df["Created Time"] = pd.to_datetime(contacts_df["Created Time"], dayfirst=True)
        contacts_df["Modified Time"] = pd.to_datetime(contacts_df["Modified Time"], dayfirst=True)
        
        # Calls
        calls_df = calls_df.drop_duplicates()
        calls_df["Call Start Time"] = pd.to_datetime(calls_df["Call Start Time"], dayfirst=True)
        calls_df["Call Duration (in seconds)"] = pd.to_numeric(calls_df["Call Duration (in seconds)"])
        calls_df["Call Duration (in seconds)"] = calls_df["Call Duration (in seconds)"].fillna(calls_df["Call Duration (in seconds)"].median())
        calls_df = calls_df.rename(columns={"CONTACTID":"Client_id"})
        
        # Deals
        deals_df = deals_df.drop_duplicates()
        deals_df = deals_df.rename(columns={"Contact Name":"Client_id"})
        deals_df["Created Time"] = pd.to_datetime(deals_df["Created Time"], dayfirst=True)
        deals_df["Closing Date"] = pd.to_datetime(deals_df["Closing Date"], dayfirst=True)
        
        # Обработка сумм
        s = deals_df["Initial Amount Paid"].astype(str)
        s = s.str.replace("nan", "0")
        s = s.str.replace("€", "")
        s = s.str.replace(" ", "")
        s = s.str.replace(".", "")
        s = s.str.replace(",", ".")
        deals_df["Initial Amount Paid"] = pd.to_numeric(s)
        deals_df["Initial Amount Paid"] = deals_df["Initial Amount Paid"].fillna(0)
        
        s2 = deals_df["Offer Total Amount"].astype(str)
        s2 = s2.str.replace("nan", "0")
        s2 = s2.str.replace("€", "")
        s2 = s2.str.replace(" ", "")
        s2 = s2.str.replace(".", "")
        s2 = s2.str.replace(",", ".")
        deals_df["Offer Total Amount"] = pd.to_numeric(s2)
        deals_df["Offer Total Amount"] = deals_df["Offer Total Amount"].fillna(0)
        
        deals_df["Months of study"] = pd.to_numeric(deals_df["Months of study"])
        deals_df["Course duration"] = pd.to_numeric(deals_df["Course duration"])
        
        # SLA обработка
        deals_df["SLA"] = deals_df["SLA"].astype(str).str.replace("nan", "00:00:00")
        deals_df["SLA_time"] = pd.to_timedelta(deals_df["SLA"], errors='coerce')
        deals_df["SLA_minutes"] = deals_df["SLA_time"].dt.total_seconds() / 60
        deals_df["SLA_minutes"] = deals_df["SLA_minutes"].fillna(0)
        
        # Обработка городов
        deals_df["City"] = deals_df["City"].astype(str).str.strip()
        city_mapping = {
            'berlin': 'Berlin', 'BERLIN': 'Berlin', 'Берлин': 'Berlin',
            'münchen': 'Munich', 'München': 'Munich', 'munich': 'Munich', 'Мюнхен': 'Munich',
            'hamburg': 'Hamburg', 'Гамбург': 'Hamburg',
            'wien': 'Vienna', 'Wien': 'Vienna', 'vienna': 'Vienna', 'Вена': 'Vienna',
            'köln': 'Cologne', 'Köln': 'Cologne', 'cologne': 'Cologne', 'Кёльн': 'Cologne',
            'frankfurt': 'Frankfurt', 'Франкфурт': 'Frankfurt',
            'stuttgart': 'Stuttgart', 'Штутгарт': 'Stuttgart',
            'düsseldorf': 'Dusseldorf', 'Düsseldorf': 'Dusseldorf', 'dusseldorf': 'Dusseldorf', 'Дюссельдорф': 'Dusseldorf',
            'leipzig': 'Leipzig', 'Лейпциг': 'Leipzig',
            'warszawa': 'Warsaw', 'Warszawa': 'Warsaw', 'warsaw': 'Warsaw', 'Варшава': 'Warsaw',
            'Unknown': 'Неизвестно', '-': 'Неизвестно', 'nan': 'Неизвестно'
        }
        deals_df["City"] = deals_df["City"].replace(city_mapping)
        
        # Education Type
        deals_df["Education Type"] = deals_df["Education Type"].astype(str)
        deals_df["Education Type"] = deals_df["Education Type"].str.strip()
        deals_df["Education Type"] = deals_df["Education Type"].replace("Unknown", "Неизвестно")
        deals_df["Education Type"] = deals_df["Education Type"].replace("#REF!", "Неизвестно")
        deals_df["Education Type"] = deals_df["Education Type"].replace("nan", "Неизвестно")
        
        # Spend
        spend_df = spend_df.drop_duplicates()
        spend_df["Date"] = pd.to_datetime(spend_df["Date"])
        spend_df["Impressions"] = pd.to_numeric(spend_df["Impressions"])
        spend_df["Spend"] = pd.to_numeric(spend_df["Spend"])
        spend_df["Clicks"] = pd.to_numeric(spend_df["Clicks"])
        
        return contacts_df, calls_df, deals_df, spend_df
    except Exception as e:
        st.error(f"Ошибка загрузки данных: {e}")
        return None, None, None, None

# Загружаем данные
contacts_df, calls_df, deals_df, spend_df = load_data()

if contacts_df is not None:
    # Заголовок
    st.title("📊 Анализ CRM данных")
    st.markdown("---")
    
    # Боковая панель с фильтрами
    st.sidebar.title("🔍 Фильтры")
    
    # Общие фильтры по датам
    st.sidebar.subheader("📅 Фильтр по датам")
    
    # Получаем диапазон дат
    min_date = deals_df['Created Time'].min().date()
    max_date = deals_df['Created Time'].max().date()
    
    date_range = st.sidebar.date_input(
        "Выберите период",
        value=(min_date, max_date),
        min_value=min_date,
        max_value=max_date
    )
    
    # Применяем фильтр по датам
    if len(date_range) == 2:
        start_date, end_date = date_range
        deals_df = deals_df[
            (deals_df['Created Time'].dt.date >= start_date) & 
            (deals_df['Created Time'].dt.date <= end_date)
        ]
        calls_df = calls_df[
            (calls_df['Call Start Time'].dt.date >= start_date) & 
            (calls_df['Call Start Time'].dt.date <= end_date)
        ]
        contacts_df = contacts_df[
            (contacts_df['Created Time'].dt.date >= start_date) & 
            (contacts_df['Created Time'].dt.date <= end_date)
        ]
    
    # Создаем вкладки
    tab1, tab2, tab3, tab4 = st.tabs(["📞 Звонки", "🤝 Сделки", "👥 Контакты", "💰 Расходы"])
    
    with tab1:
        st.header("📞 Анализ звонков")
        
        # Фильтры для звонков
        col1, col2 = st.columns(2)
        
        with col1:
            # Фильтр по длительности звонка
            min_duration = calls_df['Call Duration (in seconds)'].min()
            max_duration = calls_df['Call Duration (in seconds)'].max()
            duration_range = st.slider(
                "Длительность звонка (секунды)",
                min_value=int(min_duration),
                max_value=int(max_duration),
                value=(int(min_duration), int(max_duration))
            )
            calls_filtered = calls_df[
                (calls_df['Call Duration (in seconds)'] >= duration_range[0]) &
                (calls_df['Call Duration (in seconds)'] <= duration_range[1])
            ]
        
        with col2:
            # Основные метрики
            total_calls = len(calls_filtered)
            avg_duration = calls_filtered['Call Duration (in seconds)'].mean()
            total_duration_hours = calls_filtered['Call Duration (in seconds)'].sum() / 3600
            
            st.metric("Всего звонков", f"{total_calls:,}")
            st.metric("Средняя длительность", f"{avg_duration:.0f} сек")
            st.metric("Общее время", f"{total_duration_hours:.1f} ч")
        
        # Графики для звонков
        col1, col2 = st.columns(2)
        
        with col1:
            # Звонки по дням
            calls_by_day = calls_filtered.groupby(calls_filtered['Call Start Time'].dt.date).size()
            fig_calls = px.line(
                x=calls_by_day.index,
                y=calls_by_day.values,
                title="Звонки по дням",
                labels={'x': 'Дата', 'y': 'Количество звонков'}
            )
            st.plotly_chart(fig_calls, use_container_width=True)
        
        with col2:
            # Распределение длительности звонков
            fig_duration = px.histogram(
                calls_filtered,
                x='Call Duration (in seconds)',
                title="Распределение длительности звонков",
                nbins=50
            )
            st.plotly_chart(fig_duration, use_container_width=True)
    
    with tab2:
        st.header("🤝 Анализ сделок")
        
        # Фильтры для сделок
        col1, col2, col3 = st.columns(3)
        
        with col1:
            # Фильтр по статусу
            stages = ['Все'] + list(deals_df['Stage'].unique())
            selected_stage = st.selectbox("Статус сделки", stages)
            if selected_stage != 'Все':
                deals_filtered = deals_df[deals_df['Stage'] == selected_stage]
            else:
                deals_filtered = deals_df
        
        with col2:
            # Фильтр по городу
            cities = ['Все'] + list(deals_df['City'].unique())
            selected_city = st.selectbox("Город", cities)
            if selected_city != 'Все':
                deals_filtered = deals_filtered[deals_filtered['City'] == selected_city]
        
        with col3:
            # Фильтр по продукту
            products = ['Все'] + list(deals_df['Product'].unique())
            selected_product = st.selectbox("Продукт", products)
            if selected_product != 'Все':
                deals_filtered = deals_filtered[deals_filtered['Product'] == selected_product]
        
        # Основные метрики
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            total_deals = len(deals_filtered)
            st.metric("Всего сделок", f"{total_deals:,}")
        
        with col2:
            paid_deals = len(deals_filtered[deals_filtered['Stage'] == 'Payment Done'])
            conversion_rate = (paid_deals / total_deals * 100) if total_deals > 0 else 0
            st.metric("Конверсия", f"{conversion_rate:.1f}%")
        
        with col3:
            total_revenue = deals_filtered[deals_filtered['Stage'] == 'Payment Done']['Initial Amount Paid'].sum()
            st.metric("Выручка", f"€{total_revenue:,.0f}")
        
        with col4:
            avg_deal_value = deals_filtered[deals_filtered['Initial Amount Paid'] > 0]['Initial Amount Paid'].mean()
            st.metric("Средний чек", f"€{avg_deal_value:,.0f}")
        
        # Графики для сделок
        col1, col2 = st.columns(2)
        
        with col1:
            # Продажи по городам
            city_data = deals_filtered[deals_filtered['City'] != 'Неизвестно']['City'].value_counts().head(10)
            fig_cities = px.bar(
                x=city_data.values,
                y=city_data.index,
                orientation='h',
                title="Продажи по городам (Топ-10)",
                labels={'x': 'Количество сделок', 'y': 'Город'}
            )
            st.plotly_chart(fig_cities, use_container_width=True)
        
        with col2:
            # Сделки по продуктам
            product_data = deals_filtered['Product'].value_counts().head(10)
            fig_products = px.bar(
                x=product_data.values,
                y=product_data.index,
                orientation='h',
                title="Сделки по продуктам (Топ-10)",
                labels={'x': 'Количество сделок', 'y': 'Продукт'}
            )
            st.plotly_chart(fig_products, use_container_width=True)
        
        # Карта по топ городам
        st.subheader("🗺️ Карта по топ городам")
        
        # Координаты городов
        city_coords = {
            'Berlin': [52.5200, 13.4050],
            'Munich': [48.1351, 11.5820],
            'Hamburg': [53.5511, 9.9937],
            'Cologne': [50.9375, 6.9603],
            'Frankfurt': [50.1109, 8.6821],
            'Stuttgart': [48.7758, 9.1829],
            'Dusseldorf': [51.2277, 6.7735],
            'Leipzig': [51.3397, 12.3731],
            'Vienna': [48.2082, 16.3738],
            'Warsaw': [52.2297, 21.0122]
        }
        
        # Топ города с количеством сделок
        top_cities = deals_filtered[deals_filtered['City'] != 'Неизвестно']['City'].value_counts().head(10)
        
        # Создаем карту
        m = folium.Map(location=[50.0, 10.0], zoom_start=6)
        
        # Добавляем маркеры для топ городов
        for city, count in top_cities.items():
            if city in city_coords:
                lat, lon = city_coords[city]
                folium.CircleMarker(
                    location=[lat, lon],
                    radius=min(20, max(5, count/10)),  # Размер маркера зависит от количества сделок
                    popup=f"{city}: {count} сделок",
                    color='blue',
                    fill=True,
                    fillColor='lightblue'
                ).add_to(m)
        
        # Отображаем карту
        st_folium(m, width=700, height=400)
        
        # Дополнительные графики
        col1, col2 = st.columns(2)
        
        with col1:
            # Конверсия по источникам
            source_conversion = deals_filtered.groupby('Source')['Stage'].apply(
                lambda x: (x == 'Payment Done').sum() / len(x) * 100
            ).sort_values(ascending=False).head(10)
            
            fig_sources = px.bar(
                x=source_conversion.values,
                y=source_conversion.index,
                orientation='h',
                title="Конверсия по источникам (%)",
                labels={'x': 'Конверсия (%)', 'y': 'Источник'}
            )
            st.plotly_chart(fig_sources, use_container_width=True)
        
        with col2:
            # Топ менеджеры
            manager_data = deals_filtered['Deal Owner Name'].value_counts().head(10)
            fig_managers = px.bar(
                x=manager_data.values,
                y=manager_data.index,
                orientation='h',
                title="Топ менеджеры по количеству сделок",
                labels={'x': 'Количество сделок', 'y': 'Менеджер'}
            )
            st.plotly_chart(fig_managers, use_container_width=True)
    
    with tab3:
        st.header("👥 Анализ контактов")
        
        # Основные метрики
        col1, col2, col3 = st.columns(3)
        
        with col1:
            total_contacts = len(contacts_df)
            st.metric("Всего контактов", f"{total_contacts:,}")
        
        with col2:
            new_contacts = len(contacts_df[contacts_df['Created Time'].dt.date >= start_date])
            st.metric("Новых контактов", f"{new_contacts:,}")
        
        with col3:
            # Контакты по дням
            contacts_by_day = contacts_df.groupby(contacts_df['Created Time'].dt.date).size()
            avg_contacts_per_day = contacts_by_day.mean()
            st.metric("Среднее в день", f"{avg_contacts_per_day:.1f}")
        
        # Графики для контактов
        col1, col2 = st.columns(2)
        
        with col1:
            # Контакты по дням
            fig_contacts = px.line(
                x=contacts_by_day.index,
                y=contacts_by_day.values,
                title="Контакты по дням",
                labels={'x': 'Дата', 'y': 'Количество контактов'}
            )
            st.plotly_chart(fig_contacts, use_container_width=True)
        
        with col2:
            # Контакты по месяцам
            contacts_by_month = contacts_df.groupby(contacts_df['Created Time'].dt.to_period('M')).size()
            contacts_by_month.index = contacts_by_month.index.to_timestamp()
            
            fig_contacts_month = px.bar(
                x=contacts_by_month.index,
                y=contacts_by_month.values,
                title="Контакты по месяцам",
                labels={'x': 'Месяц', 'y': 'Количество контактов'}
            )
            st.plotly_chart(fig_contacts_month, use_container_width=True)
    
    with tab4:
        st.header("💰 Анализ расходов")
        
        # Фильтры для расходов
        col1, col2 = st.columns(2)
        
        with col1:
            # Фильтр по кампании
            campaigns = ['Все'] + list(spend_df['Campaign'].unique())
            selected_campaign = st.selectbox("Кампания", campaigns, key="spend_campaign")
            if selected_campaign != 'Все':
                spend_filtered = spend_df[spend_df['Campaign'] == selected_campaign]
            else:
                spend_filtered = spend_df
        
        with col2:
            # Основные метрики
            total_spend = spend_filtered['Spend'].sum()
            total_clicks = spend_filtered['Clicks'].sum()
            total_impressions = spend_filtered['Impressions'].sum()
            ctr = (total_clicks / total_impressions * 100) if total_impressions > 0 else 0
            
            st.metric("Общие расходы", f"€{total_spend:,.0f}")
            st.metric("CTR", f"{ctr:.2f}%")
        
        # Графики для расходов
        col1, col2 = st.columns(2)
        
        with col1:
            # Расходы по кампаниям
            spend_by_campaign = spend_filtered.groupby('Campaign')['Spend'].sum().sort_values(ascending=False).head(10)
            fig_spend = px.bar(
                x=spend_by_campaign.values,
                y=spend_by_campaign.index,
                orientation='h',
                title="Расходы по кампаниям (Топ-10)",
                labels={'x': 'Расходы (€)', 'y': 'Кампания'}
            )
            st.plotly_chart(fig_spend, use_container_width=True)
        
        with col2:
            # Расходы по времени
            spend_by_date = spend_filtered.groupby(spend_filtered['Date'].dt.date)['Spend'].sum()
            fig_spend_time = px.line(
                x=spend_by_date.index,
                y=spend_by_date.values,
                title="Расходы по дням",
                labels={'x': 'Дата', 'y': 'Расходы (€)'}
            )
            st.plotly_chart(fig_spend_time, use_container_width=True)
        
        # Дополнительные метрики
        col1, col2, col3 = st.columns(3)
        
        with col1:
            avg_spend_per_day = spend_filtered.groupby(spend_filtered['Date'].dt.date)['Spend'].sum().mean()
            st.metric("Средние расходы в день", f"€{avg_spend_per_day:,.0f}")
        
        with col2:
            cpc = total_spend / total_clicks if total_clicks > 0 else 0
            st.metric("CPC", f"€{cpc:.2f}")
        
        with col3:
            cpm = (total_spend / total_impressions * 1000) if total_impressions > 0 else 0
            st.metric("CPM", f"€{cpm:.2f}")

else:
    st.error("Не удалось загрузить данные. Убедитесь, что файлы Excel находятся в той же папке.")

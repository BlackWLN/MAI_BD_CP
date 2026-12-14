"""Локальный учебный интерфейс. Все данные поступают через FastAPI."""

import os
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo
import requests
import streamlit as st

st.set_page_config(
    page_title="Pawly · Запись к мастеру", page_icon="🐾", layout="centered"
)
API = os.getenv("API_URL", "http://localhost:8000")
TZ = ZoneInfo("Europe/Moscow")
today = datetime.now(TZ).date()
labels = {
    "confirmed": "Подтверждена",
    "completed": "Завершена",
    "cancelled": "Отменена",
    "searching": "Ищем мастера",
}


def call(path, method="GET", **kwargs):
    try:
        r = requests.request(method, API + path, timeout=10, **kwargs)
        result = r.json()
    except (requests.RequestException, ValueError):
        st.error("Нет ответа от API. Проверьте запуск сервиса и повторите запрос.")
        if st.button("Обновить данные"):
            st.rerun()
        st.stop()
    if not r.ok:
        detail = result.get("detail")
        st.error(
            f"Ошибка {r.status_code} · "
            + (detail if isinstance(detail, str) else "Проверьте поля формы")
        )
        if r.status_code == 409:
            st.info("Данные могли измениться. Обновите список и выберите доступное время.")
        if st.button("Обновить данные"):
            st.rerun()
        st.stop()
    return result


def money(value):
    return f"{value / 100:,.2f} ₽".replace(",", " ").replace(".", ",")


def local(value):
    return datetime.fromisoformat(value).astimezone(TZ)


def action(url, message, **kwargs):
    result = call(url, "POST", **kwargs)
    st.session_state.notice = message + (
        " · №" + str(result["id"]) if "id" in result else ""
    )
    st.rerun()


def select_booking(payload):
    # Сохраняем показанный слот до повторной загрузки доступного времени.
    st.session_state.pending_booking = payload


st.markdown("### 🐾 Pawly")
if "pending_booking" in st.session_state:
    payload = st.session_state.pop("pending_booking")
    st.session_state[f"history_{payload['customer_id']}"] = 0
    action("/bookings", "Запись создана", json=payload)
if "notice" in st.session_state:
    st.success(st.session_state.pop("notice"))
clients = call("/customers?sort=id&limit=200")
if not clients:
    st.info("Добавьте учебные данные командой ./pawly seed и обновите страницу.")
    st.stop()
with st.sidebar:
    st.subheader("Профиль")
    client = st.selectbox(
        "Учебный клиент",
        clients,
        index=next((i for i, c in enumerate(clients) if c["id"] == -1), 0),
        format_func=lambda x: x["name"],
    )
    st.caption(client["email"])
    pets = call("/pets", params=dict(field="customer_id", value=client["id"]))
    st.divider()
    st.markdown("**Мои питомцы**")
    for p in pets:
        st.write(p["name"])
    with st.expander("Добавить питомца"):
        species = st.selectbox("Вид", call("/species"), format_func=lambda x: x["name"])
        name = st.text_input("Кличка")
        if st.button("Добавить", disabled=not name.strip()):
            action(
                "/pets",
                "Питомец добавлен",
                json=dict(
                    customer_id=client["id"], name=name, species_id=species["id"]
                ),
            )
    st.caption("Учебный режим · Время московское")
page = st.segmented_control(
    "Раздел",
    ["Каталог", "Мои записи", "Отчёты"],
    default="Каталог",
    width="stretch",
    label_visibility="collapsed",
) or "Каталог"
if page == "Каталог":
    st.title("Запись к мастеру")
    if not pets:
        st.info("Добавьте питомца в боковой панели.")
        st.stop()
    chosen = st.multiselect(
        "Кого записать", pets, default=pets[:1], format_func=lambda p: p["name"],
        key=f"pets_{client['id']}", max_selections=20,
    )
    if not chosen:
        st.info("Выберите хотя бы одного питомца.")
        st.stop()
    offers = call("/offers", params={"species_id": chosen[0]["species_id"]})
    for sid in {p["species_id"] for p in chosen[1:]}:
        ids = {o["service_id"] for o in call("/offers", params={"species_id": sid})}
        offers = [o for o in offers if o["service_id"] in ids]
    if not offers:
        st.info("Нет общей услуги для выбранных питомцев.")
        st.stop()
    service = st.selectbox("Услуга", list(dict.fromkeys(o["service"] for o in offers)))
    for offer in offers:
        if offer["service"] != service:
            continue
        key = f"{offer['executor_id']}_{offer['service_id']}"
        with st.container(border=True):
            left, right = st.columns([3, 1])
            left.subheader(offer["executor"])
            left.caption(f"{offer['organization']} · {offer['minutes']} мин")
            right.markdown("#### " + money(offer["price"]))
            slots = call(
                "/slots", params={f: offer[f] for f in ("executor_id", "service_id")}
            )
            if not slots:
                st.caption("Свободного времени пока нет")
                continue
            days = sorted({local(s["starts"]).date() for s in slots})
            a, b = st.columns(2)
            day = a.selectbox(
                "Дата",
                days,
                format_func=lambda d: d.strftime("%d.%m.%Y"),
                key="day" + key,
            )
            start = b.selectbox(
                "Начало",
                [s["starts"] for s in slots if local(s["starts"]).date() == day],
                format_func=lambda t: local(t).strftime("%H:%M"),
                key="time" + key,
            )
            st.button(
                "Записаться", key=key, type="primary", width="stretch",
                on_click=select_booking,
                args=(dict(
                    customer_id=client["id"],
                    pet_ids=[p["id"] for p in chosen],
                    starts=start,
                    executor_id=offer["executor_id"],
                    service_id=offer["service_id"],
                ),),
            )
elif page == "Мои записи":
    st.title("Мои записи")
    page_key = f"history_{client['id']}"
    offset = st.session_state.get(page_key, 0)
    rows = call("/bookings", params=dict(customer_id=client["id"], limit=11, offset=offset))
    if offset and not rows:
        st.session_state[page_key] = 0
        st.rerun()
    if not rows:
        st.info("Записей пока нет. Выберите услугу в каталоге.")
    for row in rows[:10]:
        i = row["id"]
        url = f"/bookings/{i}"
        with st.container(border=True):
            st.caption(
                f"№{i}　·　{labels[row['status']]}　·　{local(row['starts']):%d.%m.%Y в %H:%M}"
            )
            st.subheader(row["service"] + " · " + ", ".join(row["pets"]))
            st.write(
                (row["executor"] or "Без исполнителя") + "　·　" + money(row["price"])
            )
            if row["status"] == "searching":
                variants = [
                    o
                    for o in call("/offers")
                    if o["service_id"] == row["service_id"]
                    and o["executor_id"] not in row["excluded"]
                ]
                if not variants:
                    st.caption("Других исполнителей нет")
                for o in variants:
                    if st.button(
                        f"Выбрать · {o['executor']} · {money(o['price'])}",
                        key=f"pick{i}_{o['executor_id']}",
                    ):
                        action(
                            url + "/accept",
                            "Исполнитель выбран",
                            params={"executor_id": o["executor_id"]},
                        )
            a, b, c = st.columns(3)
            if row["status"] == "confirmed":
                if a.button("Сменить мастера", key=f"change{i}"):
                    action(url + "/rematch", "Открыт новый подбор")
                if b.button("Завершить", key=f"done{i}"):
                    action(url + "/status?status=completed", "Запись завершена")
            if row["status"] in ("confirmed", "searching") and c.button(
                "Отменить", key=f"cancel{i}"
            ):
                action(url + "/status?status=cancelled", "Запись отменена")
    if offset or len(rows) > 10:
        prev, nxt = st.columns(2)
        if prev.button("Назад", disabled=offset == 0):
            st.session_state[page_key] = offset - 10
            st.rerun()
        if nxt.button("Далее", disabled=len(rows) <= 10):
            st.session_state[page_key] = offset + 10
            st.rerun()
else:
    st.title("Отчёты организации")
    orgs = call("/organizations")
    org = st.selectbox(
        "Организация",
        orgs,
        index=next((i for i, o in enumerate(orgs) if o["id"] == -1), 0),
        format_func=lambda o: o["name"],
    )
    a, b = st.columns(2)
    start = a.date_input("С", date(2026, 1, 1))
    end = b.date_input(
        "По включительно", max(today + timedelta(days=31), date(2026, 1, 31))
    )
    if start > end:
        st.warning("Начало периода позже окончания.")
        st.stop()
    if (end - start).days >= 3660:
        st.warning("Выберите период не длиннее 3660 дней.")
        st.stop()
    if st.button("Обновить суммы заказов", type="primary"):
        action("/reports/refresh", "Сводка обновлена")
    st.caption(
        "Загрузка рассчитывается при открытии. После завершения заказа обновите суммы."
    )
    params = dict(org=org["id"], start=start, end=end + timedelta(days=1))
    months = call("/reports/monthly", params=params)
    load = call("/reports/load", params=params)
    a, b = st.columns(2)
    a.metric("Завершено заказов", sum(m["orders"] for m in months))
    b.metric("Стоимость услуг", money(sum(m["kopecks"] for m in months)))
    st.subheader("Стоимость по месяцам")
    st.bar_chart(
        {
            "Месяц": [m["month_start"][:7] for m in months],
            "Рубли": [m["kopecks"] / 100 for m in months],
        },
        x="Месяц",
        y="Рубли",
        color="#147564",
    )
    st.subheader("Загрузка мастеров")
    st.dataframe(
        [
            {
                "Место": r["place"],
                "Мастер": r["name"],
                "Часы смен": r["hours"],
                "Занятые часы": r["busy"],
                "Загрузка": "Нет смен" if r["pct"] is None else f'{r["pct"]:g} %',
            }
            for r in load
        ],
        hide_index=True,
        width="stretch",
    )

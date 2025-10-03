import streamlit as st
import pandas as pd
import os
from datetime import date

st.set_page_config(page_title="Tómbola Virtual", page_icon="🎲", layout="centered")

st.title("🎲 Tómbola Virtual")
st.write("Registra jugadores (6 números), carga las 20 decenas del sorteo y mira quién tiene 6 o 5 aciertos.")

# --- Archivos usados ---
FILE_JUGADORES = "jugadores.csv"
FILE_HISTORIAL = "historial.csv"

# Asegurar que existan los CSV
def ensure_files():
    if not os.path.exists(FILE_JUGADORES):
        pd.DataFrame(columns=["Nombre","N1","N2","N3","N4","N5","N6"]).to_csv(FILE_JUGADORES, index=False)
    if not os.path.exists(FILE_HISTORIAL):
        pd.DataFrame(columns=["Fecha","Sorteo","Ganadores 6","Ganadores 5"]).to_csv(FILE_HISTORIAL, index=False)

ensure_files()

# Funciones auxiliares
def load_jugadores():
    return pd.read_csv(FILE_JUGADORES)

def load_historial():
    return pd.read_csv(FILE_HISTORIAL)

def validar_numeros_texto(txt, expected_count):
    """Devuelve lista de ints si está OK, si no lanza ValueError"""
    parts = [p.strip() for p in txt.split(",") if p.strip() != ""]
    nums = [int(p) for p in parts]  # ValueError si no es número
    if len(nums) != expected_count:
        raise ValueError(f"Se requieren {expected_count} números (has puesto {len(nums)})")
    for n in nums:
        if n < 0 or n > 99:
            raise ValueError("Los números deben estar entre 0 y 99")
    if len(set(nums)) != len(nums):
        raise ValueError("No debe haber números repetidos")
    return nums

# Cargar datos
jugadores = load_jugadores()
historial = load_historial()

# -------------------------------------------------------
# 1) Registro de jugadores
# -------------------------------------------------------
st.header("📝 Añadir jugador")
with st.form("form_add"):
    nombre = st.text_input("Nombre del jugador")
    numeros_txt = st.text_input("6 números separados por comas (ej: 05,12,23,45,67,89)")
    submit_add = st.form_submit_button("Agregar jugador")

if submit_add:
    if not nombre.strip():
        st.error("Escribe el nombre del jugador.")
    else:
        try:
            nums = validar_numeros_texto(numeros_txt, 6)
            jugadores = load_jugadores()  # recargar por si cambió
            if nombre in jugadores["Nombre"].values:
                st.error("Ya existe un jugador con ese nombre. Usa Gestión para modificarlo.")
            else:
                nueva = {"Nombre": nombre, "N1": nums[0], "N2": nums[1], "N3": nums[2],
                         "N4": nums[3], "N5": nums[4], "N6": nums[5]}
                jugadores = pd.concat([jugadores, pd.DataFrame([nueva])], ignore_index=True)
                jugadores.to_csv(FILE_JUGADORES, index=False)
                st.success(f"Jugador {nombre} agregado ✅")
                st.rerun()
        except ValueError as e:
            st.error(str(e))

st.subheader("Lista de jugadores")
st.dataframe(jugadores if not jugadores.empty else pd.DataFrame(columns=["Nombre","N1","N2","N3","N4","N5","N6"]))

# -------------------------------------------------------
# 2) Gestión (editar / eliminar)
# -------------------------------------------------------
st.header("⚙️ Gestión de jugadores")
if not jugadores.empty:
    jugador_sel = st.selectbox("Selecciona jugador", jugadores["Nombre"].tolist())
    fila = jugadores[jugadores["Nombre"] == jugador_sel].iloc[0]
    actuales = ", ".join(f"{int(fila[c]):02d}" for c in ["N1","N2","N3","N4","N5","N6"])
    st.write("Números actuales:", actuales)

    nuevos_txt = st.text_input("Modificar números (6 separados por comas)", value=actuales, key="edit_nums")
    if st.button("✏️ Guardar cambios"):
        try:
            nums = validar_numeros_texto(nuevos_txt, 6)
            jugadores.loc[jugadores["Nombre"] == jugador_sel, ["N1","N2","N3","N4","N5","N6"]] = nums
            jugadores.to_csv(FILE_JUGADORES, index=False)
            st.success(f"Números de {jugador_sel} actualizados ✅")
            st.rerun()
        except ValueError as e:
            st.error(str(e))

    if st.button("❌ Eliminar jugador"):
        jugadores = jugadores[jugadores["Nombre"] != jugador_sel]
        jugadores.to_csv(FILE_JUGADORES, index=False)
        st.success(f"Jugador {jugador_sel} eliminado ✅")
        st.rerun()
else:
    st.info("No hay jugadores aún. Añádelos arriba.")

# -------------------------------------------------------
# 3) Ingresar sorteo y calcular ganadores
# -------------------------------------------------------
st.header("🎯 Ingresar las 20 decenas del sorteo")
st.write("Formato: 20 números separados por comas (ej: 05,11,23,...). Deben ser 20, sin repetir, entre 0 y 99.")
sorteo_txt = st.text_area("20 decenas (separadas por comas)")

if st.button("Calcular ganadores"):
    try:
        nums_sorteo = validar_numeros_texto(sorteo_txt, 20)
        jugadores = load_jugadores()
        if jugadores.empty:
            st.error("No hay jugadores cargados.")
        else:
            resultados = []
            for _, r in jugadores.iterrows():
                player_nums = [int(r["N1"]), int(r["N2"]), int(r["N3"]), int(r["N4"]), int(r["N5"]), int(r["N6"])]
                aciertos = sum(1 for n in player_nums if n in nums_sorteo)
                resultados.append({"Jugador": r["Nombre"], "Aciertos": aciertos})

            ranking = pd.DataFrame(resultados).sort_values(by="Aciertos", ascending=False).reset_index(drop=True)
            st.subheader("🏆 Tabla de aciertos")
            st.table(ranking)

            gan6 = ranking[ranking["Aciertos"] == 6]["Jugador"].tolist()
            gan5 = ranking[ranking["Aciertos"] == 5]["Jugador"].tolist()

            if gan6:
                st.success("🎉 Ganadores con 6 aciertos: " + ", ".join(gan6))
            elif gan5:
                st.info("🏅 Ganadores con 5 aciertos: " + ", ".join(gan5))
            else:
                st.warning("😅 Nadie acertó 5 o 6 esta vez (queda vacante).")

            # Guardar en historial
            nueva = {
                "Fecha": date.today().strftime("%d/%m/%Y"),
                "Sorteo": ", ".join(f"{n:02d}" for n in nums_sorteo),
                "Ganadores 6": ", ".join(gan6) if gan6 else "Vacante",
                "Ganadores 5": ", ".join(gan5) if gan5 else "Vacante"
            }
            historial = load_historial()
            historial = pd.concat([historial, pd.DataFrame([nueva])], ignore_index=True)
            historial.to_csv(FILE_HISTORIAL, index=False)

    except ValueError as e:
        st.error(str(e))

# -------------------------------------------------------
# 4) Historial y exportar
# -------------------------------------------------------
st.header("📜 Historial de sorteos")
historial = load_historial()
if not historial.empty:
    st.dataframe(historial.sort_values(by="Fecha", ascending=False))
else:
    st.info("Aún no hay sorteos registrados.")

# Botones para descargar CSV
st.download_button("⬇️ Descargar jugadores (CSV)",
                   data=load_jugadores().to_csv(index=False).encode("utf-8"),
                   file_name="jugadores.csv",
                   mime="text/csv")

st.download_button("⬇️ Descargar historial (CSV)",
                   data=load_historial().to_csv(index=False).encode("utf-8"),
                   file_name="historial.csv",
                   mime="text/csv")
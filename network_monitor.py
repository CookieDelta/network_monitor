import socket
import time
import datetime
import matplotlib.pyplot as plt
import matplotlib.animation as animation
import matplotlib
import csv
import os
import sys

#  CONFIG 
HOST = "8.8.8.8"   
PORT = 53          
max_points = 100
thresholds = (60, 100)  

# VARIABLES
latencies = []
high_latency_events = []
historical_drops = []
lost_packets = 0
total_packets = 0
start_time = datetime.datetime.now()
if getattr(sys, 'frozen', False):
    base_path = os.path.dirname(sys.executable)
else:
    base_path = os.path.dirname(os.path.abspath(__file__))
runs_dir = os.path.join(base_path, "runs")
os.makedirs(runs_dir, exist_ok=True)

# CSV
csv_filename = os.path.join(runs_dir,f"ping_log_{start_time.strftime('%Y%m%d_%H%M%S')}.csv")
with open(csv_filename, "w", newline="") as f:
    writer = csv.writer(f)
    writer.writerow(["timestamp", "latency_ms"])  # cabecera

# Función ping TCP
def tcp_ping(host=HOST, port=PORT, timeout=1):
    """Devuelve latencia en ms o None si falla"""
    start = time.time()
    try:
        sock = socket.create_connection((host, port), timeout=timeout)
        sock.close()
        return (time.time() - start) * 1000
    except Exception:
        return None

# Función de actualización
def update(frame):
    global latencies, historical_drops, lost_packets, total_packets, high_latency_events

    latency = tcp_ping()
    total_packets += 1
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    # Guardar al CSV
    with open(csv_filename, "a", newline="") as f:
        writer = csv.writer(f)
        writer.writerow([timestamp, f"{latency:.3f}" if latency is not None else "DROP"])

    # Procesar dato
    if latency is None:
        latencies.append(None)
        historical_drops.append(timestamp)
        lost_packets += 1
        print("❌ Paquete perdido")
    else:
        latencies.append(latency)
        print(f"{latency:.3f} ms")
        if latency > thresholds[1]:
            high_latency_events.append(timestamp)

    # Mantener buffer de últimos 100 puntos
    if len(latencies) > max_points:
        latencies = latencies[-max_points:]

    # Máximo local
    valid_latencies = [p for p in latencies if p is not None]
    max_local = max(valid_latencies) if valid_latencies else 0

    # -------- GRAFICO --------
    ax.clear()
    ax.set_facecolor("#2e2e2e")  # fondo oscuro
    fig.patch.set_facecolor("#2e2e2e")

    # Título con stats
    loss_rate = (lost_packets / total_packets) * 100
    ax.set_title(
        f"Ping TCP a {HOST}:{PORT}\n"
        f"Inicio: {start_time.strftime('%H:%M:%S')} | "
        f"Pérdida: {loss_rate:.1f}% ({lost_packets}) | "
        f"Máx local: {max_local:.1f} ms | "
        f"> {thresholds[1]} ms: {len(high_latency_events)}",
        color="white"
    )

    ax.set_xlabel("N° de muestra", color="white")
    ax.set_ylabel("Latencia (ms)", color="white")

    # Rescale dinámico
    max_y = max(valid_latencies + [thresholds[1]]) if valid_latencies else thresholds[1]
    ylim_top = max(max_y * 1.1, thresholds[1] * 1.1)  # +10% margen
    ax.set_ylim(0, ylim_top)

    # Limpiar spans anteriores
    [span.remove() for span in ax.collections if isinstance(span, matplotlib.collections.PolyCollection)]

    # Franjas de colores
    ax.axhspan(0, thresholds[0], facecolor="green", alpha=0.1)
    ax.axhspan(thresholds[0], thresholds[1], facecolor="yellow", alpha=0.1)
    ax.axhspan(thresholds[1], ylim_top, facecolor="red", alpha=0.1)

    # Datos válidos
    xs = [i for i, p in enumerate(latencies) if p is not None]
    ys = [p for p in latencies if p is not None]

    ax.plot(xs, ys, linestyle="-", linewidth=1, color="cyan", label="Latencia")
    ax.scatter(xs, ys, s=15, color="cyan")

    # Pérdidas
    for i, p in enumerate(latencies):
        if p is None:
            ax.scatter(i, 0, color="red", marker="x", s=30,
                       label="Pérdida" if i == 0 else "")

    # Ping actual en esquina superior izquierda
    if latency is not None:
        ax.text(0.02, 0.95, f"Ping actual: {latency:.2f} ms",
                transform=ax.transAxes, color="white",
                fontsize=10, verticalalignment='top')
    else:
        ax.text(0.02, 0.95, "Ping actual: DROP",
                transform=ax.transAxes, color="red",
                fontsize=10, verticalalignment='top')

    # Estilo
    ax.tick_params(axis='x', colors='white')
    ax.tick_params(axis='y', colors='white')
    ax.spines['bottom'].set_color('white')
    ax.spines['left'].set_color('white')
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    ax.grid(True, color="gray", alpha=0.3)

    ax.legend(loc="upper right", facecolor="#2e2e2e",
              edgecolor="white", labelcolor="white")

# Inicializar gráfico
fig, ax = plt.subplots()
ani = animation.FuncAnimation(fig, update, interval=1000, cache_frame_data=False)
plt.show()

"""
FSM - Lampu Lalu Lintas
States: Merah, Kuning (ke Hijau), Hijau, Kuning (ke Merah), Darurat

Tabel Transisi:
  Merah   + timer_habis     -> Kuning (menuju Hijau)
  Kuning  + timer_habis     -> Hijau  (atau Merah, tergantung arah)
  Hijau   + timer_habis     -> Kuning (menuju Merah)
  *       + darurat_aktif   -> Darurat
  Darurat + darurat_selesai -> Merah

Durasi timer tiap state: 10 detik
"""

from enum import Enum, auto
import time
import threading


# ── States ───────────────────────────────────────────────────────────────────

class State(Enum):
    MERAH            = auto()
    KUNING_KE_HIJAU  = auto()   # kuning sebelum hijau
    HIJAU            = auto()
    KUNING_KE_MERAH  = auto()   # kuning sebelum merah
    DARURAT          = auto()


# ── Events ───────────────────────────────────────────────────────────────────

class Event(Enum):
    TIMER_HABIS      = "timer_habis"
    DARURAT_AKTIF    = "darurat_aktif"
    DARURAT_SELESAI  = "darurat_selesai"


# ── FSM ──────────────────────────────────────────────────────────────────────

class TrafficLightFSM:
    DURASI_TIMER = 10  # detik

    # Format: (state_sekarang, event) -> state_berikutnya
    TABEL_TRANSISI = {
        (State.MERAH,            Event.TIMER_HABIS):     State.KUNING_KE_HIJAU,
        (State.KUNING_KE_HIJAU,  Event.TIMER_HABIS):     State.HIJAU,
        (State.HIJAU,            Event.TIMER_HABIS):     State.KUNING_KE_MERAH,
        (State.KUNING_KE_MERAH,  Event.TIMER_HABIS):     State.MERAH,

        # Dari state manapun bisa masuk darurat
        (State.MERAH,            Event.DARURAT_AKTIF):   State.DARURAT,
        (State.KUNING_KE_HIJAU,  Event.DARURAT_AKTIF):   State.DARURAT,
        (State.HIJAU,            Event.DARURAT_AKTIF):   State.DARURAT,
        (State.KUNING_KE_MERAH,  Event.DARURAT_AKTIF):   State.DARURAT,

        # Selesai darurat -> kembali ke Merah
        (State.DARURAT,          Event.DARURAT_SELESAI): State.MERAH,
    }

    LABEL = {
        State.MERAH:           "🔴 MERAH",
        State.KUNING_KE_HIJAU: "🟡 KUNING (→ Hijau)",
        State.HIJAU:           "🟢 HIJAU",
        State.KUNING_KE_MERAH: "🟡 KUNING (→ Merah)",
        State.DARURAT:         "🚨 DARURAT",
    }

    def __init__(self, state_awal: State = State.MERAH):
        self.state        = state_awal
        self.riwayat: list[tuple[str, str, str]] = []
        self._timer: threading.Timer | None = None
        self._berjalan    = False
        self._lock        = threading.Lock()
        self._sisa_detik  = 0
        print(f"[INIT] State awal : {self.LABEL[self.state]}")
        print(f"[INIT] Durasi timer: {self.DURASI_TIMER} detik\n")

    # ── internal ──────────────────────────────────────────────────────────────

    def _on_timer(self):
        """Dipanggil otomatis oleh threading.Timer setiap DURASI_TIMER detik."""
        with self._lock:
            if not self._berjalan:
                return
            self._kirim_event_internal(Event.TIMER_HABIS)
            # Jangan jadwalkan ulang jika sudah DARURAT atau sudah berhenti
            if self._berjalan and self.state != State.DARURAT:
                self._mulai_timer()

    def _mulai_timer(self):
        if self._timer:
            self._timer.cancel()
        self._sisa_detik = self.DURASI_TIMER
        self._timer = threading.Timer(self.DURASI_TIMER, self._on_timer)
        self._timer.daemon = True
        self._timer.start()

    def _batalkan_timer(self):
        if self._timer:
            self._timer.cancel()
            self._timer = None

    def _kirim_event_internal(self, event: Event) -> bool:
        kunci = (self.state, event)
        if kunci not in self.TABEL_TRANSISI:
            print(f"  ⚠️  Event '{event.value}' tidak valid di state {self.LABEL[self.state]}")
            return False

        state_lama = self.state
        self.state = self.TABEL_TRANSISI[kunci]

        self.riwayat.append((
            self.LABEL[state_lama],
            event.value,
            self.LABEL[self.state],
        ))

        ts = time.strftime("%H:%M:%S")
        print(f"  [{ts}]  {self.LABEL[state_lama]}  --[{event.value}]-->  {self.LABEL[self.state]}")
        return True

    # ── public API ────────────────────────────────────────────────────────────

    def mulai(self):
        """Mulai FSM — timer berjalan otomatis tiap 10 detik."""
        with self._lock:
            if self._berjalan:
                print("  FSM sudah berjalan.")
                return
            self._berjalan = True
            self._mulai_timer()
            print(f"  ▶  FSM dimulai. Timer {self.DURASI_TIMER}s aktif.\n")

    def berhenti(self):
        """Hentikan FSM dan batalkan timer."""
        with self._lock:
            self._berjalan = False
            self._batalkan_timer()
            print("\n  ■  FSM dihentikan.")

    def darurat(self):
        """Picu kondisi darurat secara manual (thread-safe)."""
        with self._lock:
            if self.state == State.DARURAT:
                print("  ⚠️  Sudah dalam mode darurat.")
                return
            self._batalkan_timer()          # hentikan timer dulu
            self._kirim_event_internal(Event.DARURAT_AKTIF)

    def selesai_darurat(self):
        """Akhiri kondisi darurat, kembali ke MERAH dan timer jalan lagi."""
        with self._lock:
            ok = self._kirim_event_internal(Event.DARURAT_SELESAI)
            if ok and self._berjalan:
                self._mulai_timer()

    def kirim_event(self, event: Event) -> bool:
        """Kirim event manual (thread-safe)."""
        with self._lock:
            return self._kirim_event_internal(event)

    def tampilkan_riwayat(self):
        print("\n" + "=" * 60)
        print("  RIWAYAT TRANSISI")
        print("=" * 60)
        for i, (dari, ev, ke) in enumerate(self.riwayat, 1):
            print(f"  {i:2}. {dari}  --[{ev}]-->  {ke}")
        print("=" * 60)

    @property
    def state_sekarang(self) -> str:
        return self.LABEL[self.state]


# ── Demo ─────────────────────────────────────────────────────────────────────

def main():
    print("=" * 60)
    print("  SIMULASI FSM LAMPU LALU LINTAS (timer 10 detik)")
    print("=" * 60 + "\n")

    fsm = TrafficLightFSM(state_awal=State.MERAH)
    fsm.mulai()

    print("  [Menunggu 2 siklus otomatis = 4 x 10 detik = 40 detik]")
    print("  [Tekan Ctrl+C untuk memicu darurat lebih awal]\n")

    try:
        # Tunggu 2 siklus penuh (4 transisi x 10 detik x 2 = 80 detik)
        # Untuk demo singkat, kita tunggu 25 detik lalu picu darurat
        time.sleep(25)

        print("\n  [Kondisi darurat dipicu setelah 25 detik!]")
        fsm.darurat()

        time.sleep(5)
        print("\n  [Darurat selesai, kembali normal]")
        fsm.selesai_darurat()

        # Biarkan jalan 1 siklus lagi
        time.sleep(40)

    except KeyboardInterrupt:
        pass

    fsm.berhenti()
    fsm.tampilkan_riwayat()
    print(f"\nState akhir: {fsm.state_sekarang}")


if __name__ == "__main__":
    main()

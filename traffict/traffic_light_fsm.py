"""
FSM - Lampu Lalu Lintas
States: Merah, Kuning (ke Hijau), Hijau, Kuning (ke Merah), Darurat

Tabel Transisi:
  Merah   + timer_habis     -> Kuning (menuju Hijau)
  Kuning  + timer_habis     -> Hijau  (atau Merah, tergantung arah)
  Hijau   + timer_habis     -> Kuning (menuju Merah)
  *       + darurat_aktif   -> Darurat
  Darurat + darurat_selesai -> Merah
"""

from enum import Enum, auto
import time


# ── States ───────────────────────────────────────────────────────────────────

class State(Enum):
    MERAH         = auto()
    KUNING_KE_HIJAU  = auto()   # kuning sebelum hijau
    HIJAU         = auto()
    KUNING_KE_MERAH  = auto()   # kuning sebelum merah
    DARURAT       = auto()


# ── Events ───────────────────────────────────────────────────────────────────

class Event(Enum):
    TIMER_HABIS      = "timer_habis"
    DARURAT_AKTIF    = "darurat_aktif"
    DARURAT_SELESAI  = "darurat_selesai"


# ── FSM ──────────────────────────────────────────────────────────────────────

class TrafficLightFSM:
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
        self.state = state_awal
        self.riwayat: list[tuple[str, str, str]] = []  # (dari, event, ke)
        print(f"[INIT] State awal: {self.LABEL[self.state]}\n")

    def kirim_event(self, event: Event) -> bool:
        """
        Proses satu event. Kembalikan True jika transisi berhasil.
        """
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

        print(f"  {self.LABEL[state_lama]}  --[{event.value}]-->  {self.LABEL[self.state]}")
        return True

    def tampilkan_riwayat(self):
        print("\n" + "=" * 55)
        print("  RIWAYAT TRANSISI")
        print("=" * 55)
        for i, (dari, ev, ke) in enumerate(self.riwayat, 1):
            print(f"  {i:2}. {dari}  --[{ev}]-->  {ke}")
        print("=" * 55)

    @property
    def state_sekarang(self) -> str:
        return self.LABEL[self.state]


# ── Simulasi ─────────────────────────────────────────────────────────────────

def simulasi_normal(fsm: TrafficLightFSM, siklus: int = 2):
    """Simulasi siklus normal tanpa gangguan."""
    print(f"── Siklus Normal ({siklus}x) ─────────────────────────────────")
    # 1 siklus penuh = Merah -> Kuning -> Hijau -> Kuning -> Merah
    for _ in range(siklus):
        fsm.kirim_event(Event.TIMER_HABIS)  # Merah -> Kuning
        fsm.kirim_event(Event.TIMER_HABIS)  # Kuning -> Hijau
        fsm.kirim_event(Event.TIMER_HABIS)  # Hijau  -> Kuning
        fsm.kirim_event(Event.TIMER_HABIS)  # Kuning -> Merah
    print()


def simulasi_darurat(fsm: TrafficLightFSM):
    """Simulasi kondisi darurat di tengah siklus."""
    print("── Skenario Darurat ──────────────────────────────────────")
    fsm.kirim_event(Event.TIMER_HABIS)   # Merah -> Kuning
    fsm.kirim_event(Event.TIMER_HABIS)   # Kuning -> Hijau
    fsm.kirim_event(Event.DARURAT_AKTIF) # Hijau  -> Darurat
    print("  [jeda... menangani kondisi darurat]\n")
    fsm.kirim_event(Event.DARURAT_SELESAI) # Darurat -> Merah
    print()


def simulasi_event_tidak_valid(fsm: TrafficLightFSM):
    """Coba kirim event yang tidak relevan."""
    print("── Event Tidak Valid ─────────────────────────────────────")
    fsm.kirim_event(Event.DARURAT_SELESAI)  # Tidak valid di state Merah
    print()


# ── Main ─────────────────────────────────────────────────────────────────────

def main():
    print("=" * 55)
    print("  SIMULASI FSM LAMPU LALU LINTAS")
    print("=" * 55 + "\n")

    fsm = TrafficLightFSM(state_awal=State.MERAH)

    simulasi_normal(fsm, siklus=1)
    simulasi_darurat(fsm)
    simulasi_event_tidak_valid(fsm)
    simulasi_normal(fsm, siklus=1)

    fsm.tampilkan_riwayat()
    print(f"\nState akhir: {fsm.state_sekarang}")


if __name__ == "__main__":
    main()

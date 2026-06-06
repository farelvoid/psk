"""
GUI Simulasi Lampu Lalu Lintas — FSM
Versi Redesign: Layout lebih rapi dan proporsional

Cara menjalankan:
  pip install pygame
  python gui_traffic_light.py

Pastikan file traffic_light_fsm.py ada di folder yang sama.
"""

import pygame
import sys
import time
from traffic_light_fsm import TrafficLightFSM, State, Event

# ── Konfigurasi ──────────────────────────────────────────────────────────────

LEBAR, TINGGI = 960, 680
FPS = 60

DURASI_STATE = {
    State.MERAH:           5,
    State.KUNING_KE_HIJAU: 2,
    State.HIJAU:           5,
    State.KUNING_KE_MERAH: 2,
    State.DARURAT:         None,
}

# ── Palet warna ───────────────────────────────────────────────────────────────

BG           = (18,  20,  28)
PANEL_BG     = (26,  29,  40)
PANEL_BORDER = (50,  55,  75)
CARD_BG      = (32,  36,  50)

ABU_MUDA     = (90,  95, 115)
PUTIH        = (235, 238, 248)
PUTIH_REDUP  = (140, 145, 165)

MERAH_NYALA   = (255,  65,  65)
MERAH_REDUP   = ( 70,  18,  18)
KUNING_NYALA  = (255, 215,  40)
KUNING_REDUP  = ( 72,  58,   8)
HIJAU_NYALA   = ( 45, 225,  95)
HIJAU_REDUP   = (  8,  60,  22)
ORANYE_NYALA  = (255, 140,  10)

BTN_NORMAL    = (42,  46,  64)
BTN_HOVER     = (60,  65,  90)
BTN_DARURAT   = (140,  28,  28)
BTN_DAR_HOVER = (185,  45,  45)
BTN_SELESAI   = ( 25,  95,  48)
BTN_SEL_HOVER = ( 40, 140,  72)
BTN_DISABLED  = (30,  33,  45)

WARNA_LAMPU = {
    State.MERAH:           (MERAH_NYALA,  KUNING_REDUP, HIJAU_REDUP),
    State.KUNING_KE_HIJAU: (MERAH_REDUP,  KUNING_NYALA, HIJAU_REDUP),
    State.HIJAU:           (MERAH_REDUP,  KUNING_REDUP, HIJAU_NYALA),
    State.KUNING_KE_MERAH: (MERAH_REDUP,  KUNING_NYALA, HIJAU_REDUP),
    State.DARURAT:         (ORANYE_NYALA, ORANYE_NYALA, ORANYE_NYALA),
}

NAMA_STATE = {
    State.MERAH:           "MERAH",
    State.KUNING_KE_HIJAU: "KUNING → Hijau",
    State.HIJAU:           "HIJAU",
    State.KUNING_KE_MERAH: "KUNING → Merah",
    State.DARURAT:         "DARURAT",
}

WARNA_LABEL = {
    State.MERAH:           MERAH_NYALA,
    State.KUNING_KE_HIJAU: KUNING_NYALA,
    State.HIJAU:           HIJAU_NYALA,
    State.KUNING_KE_MERAH: KUNING_NYALA,
    State.DARURAT:         ORANYE_NYALA,
}


# ── Helper: gambar rounded rect dengan border ─────────────────────────────────

def draw_rounded_rect(surf, color, rect, radius=12, border_color=None, border_w=1):
    pygame.draw.rect(surf, color, rect, border_radius=radius)
    if border_color:
        pygame.draw.rect(surf, border_color, rect, width=border_w, border_radius=radius)


# ── Tombol ───────────────────────────────────────────────────────────────────

class Tombol:
    def __init__(self, x, y, lebar, tinggi, teks, warna, warna_hover,
                 radius=10, icon=""):
        self.rect        = pygame.Rect(x, y, lebar, tinggi)
        self.teks        = teks
        self.icon        = icon
        self.warna       = warna
        self.warna_hover = warna_hover
        self.radius      = radius
        self.hovered     = False
        self.disabled    = False

    def gambar(self, surf, font):
        if self.disabled:
            draw_rounded_rect(surf, BTN_DISABLED, self.rect,
                              self.radius, PANEL_BORDER)
            label = font.render(self.teks, True, ABU_MUDA)
        else:
            w = self.warna_hover if self.hovered else self.warna
            draw_rounded_rect(surf, w, self.rect, self.radius, PANEL_BORDER)
            label = font.render(self.teks, True, PUTIH)

        surf.blit(label, label.get_rect(center=self.rect.center))

    def cek_hover(self, pos):
        self.hovered = self.rect.collidepoint(pos) and not self.disabled

    def diklik(self, pos):
        return self.rect.collidepoint(pos) and not self.disabled


# ── Aplikasi Utama ───────────────────────────────────────────────────────────

class AplikasiSimulasi:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption("Simulasi FSM — Lampu Lalu Lintas Cerdas")
        self.layar = pygame.display.set_mode((LEBAR, TINGGI))
        self.clock = pygame.time.Clock()

        # Font
        self.font_judul  = pygame.font.SysFont("Segoe UI", 20, bold=True)
        self.font_besar  = pygame.font.SysFont("Segoe UI", 34, bold=True)
        self.font_sedang = pygame.font.SysFont("Segoe UI", 18, bold=True)
        self.font_kecil  = pygame.font.SysFont("Segoe UI", 14)
        self.font_mono   = pygame.font.SysFont("Consolas", 13)
        self.font_badge  = pygame.font.SysFont("Segoe UI", 12)

        # FSM
        self.fsm = TrafficLightFSM(state_awal=State.MERAH)

        self.waktu_masuk_state = time.time()
        self.auto_jalan        = True

        self.kedip_on   = True
        self.kedip_last = time.time()

        self.log: list[str] = ["[START] State awal: MERAH"]

        # ── Layout zona ───────────────────────────────────────────────────────
        # Kiri  : lampu  x=30..440  (lebar 410)
        # Kanan : kontrol x=460..930 (lebar 470)

        KANAN_X = 460
        BTN_W   = 430
        BTN_H   = 44
        BTN_X   = KANAN_X + 20

        self.tombol_next    = Tombol(BTN_X, 190, BTN_W, BTN_H,
                                     "▶  Next  (timer habis)", BTN_NORMAL, BTN_HOVER)
        self.tombol_auto    = Tombol(BTN_X, 244, BTN_W, BTN_H,
                                     "⏸  Pause Auto", BTN_NORMAL, BTN_HOVER)
        self.tombol_darurat = Tombol(BTN_X, 318, BTN_W, BTN_H,
                                     "🚨  Aktifkan Darurat", BTN_DARURAT, BTN_DAR_HOVER)
        self.tombol_selesai = Tombol(BTN_X, 372, BTN_W, BTN_H,
                                     "✔  Darurat Selesai", BTN_SELESAI, BTN_SEL_HOVER)
        self.tombol_reset   = Tombol(BTN_X, 446, BTN_W, 38,
                                     "↺  Reset Simulasi", BTN_NORMAL, BTN_HOVER, radius=8)

        self.semua_tombol = [
            self.tombol_next, self.tombol_auto,
            self.tombol_darurat, self.tombol_selesai, self.tombol_reset,
        ]

    # ── Event ke FSM ─────────────────────────────────────────────────────────

    def kirim(self, event: Event):
        state_lama = self.fsm.state
        berhasil   = self.fsm.kirim_event(event)
        if berhasil:
            self.waktu_masuk_state = time.time()
            dari = NAMA_STATE[state_lama]
            ke   = NAMA_STATE[self.fsm.state]
            self.log.append(f"{event.value}: {dari} → {ke}")
        else:
            self.log.append(f"⚠ '{event.value}' tidak valid di {NAMA_STATE[state_lama]}")
        if len(self.log) > 12:
            self.log.pop(0)

    # ── Timer ─────────────────────────────────────────────────────────────────

    def sisa_waktu(self):
        dur = DURASI_STATE.get(self.fsm.state)
        if dur is None:
            return None
        return max(0.0, dur - (time.time() - self.waktu_masuk_state))

    def cek_auto_timer(self):
        if not self.auto_jalan or self.fsm.state == State.DARURAT:
            return
        sisa = self.sisa_waktu()
        if sisa is not None and sisa <= 0:
            self.kirim(Event.TIMER_HABIS)

    def update_kedip(self):
        if time.time() - self.kedip_last > 0.45:
            self.kedip_on   = not self.kedip_on
            self.kedip_last = time.time()

    # ── Gambar lampu ──────────────────────────────────────────────────────────

    def gambar_lampu(self):
        # Area lampu: x=30..440, y=70..650
        cx  = 220      # center horizontal lampu
        cy  = 330      # center vertical keseluruhan 3 lampu

        RADIUS   = 58
        JARAK_Y  = 148  # jarak antar pusat lampu

        CASING_W = 160
        CASING_H = 480
        CASING_R = 24

        casing_rect = pygame.Rect(cx - CASING_W//2, cy - CASING_H//2,
                                  CASING_W, CASING_H)

        # Bayangan lembut di bawah casing
        shadow = pygame.Surface((CASING_W + 20, 30), pygame.SRCALPHA)
        pygame.draw.ellipse(shadow, (0, 0, 0, 60), shadow.get_rect())
        self.layar.blit(shadow, (cx - (CASING_W+20)//2,
                                  cy + CASING_H//2 - 10))

        # Tiang
        tiang_w = 18
        tiang_h = 80
        tiang_x = cx - tiang_w // 2
        tiang_y = cy + CASING_H // 2 - 10
        pygame.draw.rect(self.layar, (35, 38, 50),
                         (tiang_x, tiang_y, tiang_w, tiang_h))
        pygame.draw.rect(self.layar, PANEL_BORDER,
                         (tiang_x, tiang_y, tiang_w, tiang_h), width=1)

        # Casing
        draw_rounded_rect(self.layar, (22, 25, 35), casing_rect,
                          CASING_R, (55, 60, 80), border_w=2)

        # Stripe dekoratif
        for oy in range(0, CASING_H, 40):
            stripe_rect = pygame.Rect(cx - CASING_W//2 + 6,
                                      cy - CASING_H//2 + oy, CASING_W - 12, 1)
            pygame.draw.rect(self.layar, (30, 33, 46), stripe_rect)

        # Warna lampu
        warna_lampu = list(WARNA_LAMPU[self.fsm.state])
        if self.fsm.state == State.DARURAT and not self.kedip_on:
            warna_lampu = [MERAH_REDUP] * 3

        posisi_y = [cy - JARAK_Y, cy, cy + JARAK_Y]

        for wy, warna in zip(posisi_y, warna_lampu):
            aktif = warna not in (MERAH_REDUP, KUNING_REDUP, HIJAU_REDUP)

            # Slot / ceruk lampu
            slot_r = pygame.Rect(cx - RADIUS - 8, wy - RADIUS - 8,
                                 (RADIUS + 8) * 2, (RADIUS + 8) * 2)
            draw_rounded_rect(self.layar, (14, 16, 24), slot_r, RADIUS + 8)

            if aktif:
                # Glow luar
                glow = pygame.Surface((RADIUS * 5, RADIUS * 5), pygame.SRCALPHA)
                for r_off, alpha in [(RADIUS*2, 18), (RADIUS, 35)]:
                    pygame.draw.circle(glow, (*warna, alpha),
                                       (RADIUS*5//2, RADIUS*5//2), r_off)
                self.layar.blit(glow,
                                (cx - RADIUS*5//2, wy - RADIUS*5//2))

            # Lingkaran utama
            pygame.draw.circle(self.layar, warna, (cx, wy), RADIUS)

            # Highlight kilap
            if aktif:
                hl = pygame.Surface((RADIUS*2, RADIUS*2), pygame.SRCALPHA)
                pygame.draw.circle(hl, (255, 255, 255, 55),
                                   (RADIUS//2, RADIUS//2), RADIUS//2)
                self.layar.blit(hl, (cx - RADIUS + 4, wy - RADIUS + 4))

    # ── Info state & timer ────────────────────────────────────────────────────

    def gambar_info_state(self):
        cx    = 220
        warna = WARNA_LABEL[self.fsm.state]

        # Label state di bawah lampu
        label_y = 615
        if self.fsm.state == State.DARURAT:
            prefix = self.font_besar.render("🚨 ", True, ORANYE_NYALA)
        nama_surf = self.font_besar.render(NAMA_STATE[self.fsm.state], True, warna)
        self.layar.blit(nama_surf, nama_surf.get_rect(center=(cx, label_y)))

        # Progress bar + countdown
        sisa = self.sisa_waktu()
        bar_y = label_y + 26
        bar_w = 200
        bar_h = 8

        if sisa is not None:
            dur = DURASI_STATE[self.fsm.state]
            pct = 1 - sisa / dur

            bg_rect  = pygame.Rect(cx - bar_w//2, bar_y, bar_w, bar_h)
            fill_rect = pygame.Rect(cx - bar_w//2, bar_y, int(bar_w * pct), bar_h)
            draw_rounded_rect(self.layar, (30, 33, 46), bg_rect, 4)
            draw_rounded_rect(self.layar, warna, fill_rect, 4)

            teks_timer = self.font_kecil.render(f"{sisa:.1f}s", True, PUTIH_REDUP)
            self.layar.blit(teks_timer,
                            teks_timer.get_rect(center=(cx, bar_y + bar_h + 14)))
        elif self.fsm.state == State.DARURAT:
            t = self.font_kecil.render("Tekan  ✔ Darurat Selesai  untuk lanjut",
                                       True, ORANYE_NYALA)
            self.layar.blit(t, t.get_rect(center=(cx, bar_y + 10)))

    # ── Panel kanan ───────────────────────────────────────────────────────────

    def gambar_panel_kanan(self):
        PANEL_X = 455
        PANEL_Y = 65
        PANEL_W = LEBAR - PANEL_X - 20
        PANEL_H = TINGGI - PANEL_Y - 20

        draw_rounded_rect(self.layar, PANEL_BG,
                          pygame.Rect(PANEL_X, PANEL_Y, PANEL_W, PANEL_H),
                          14, PANEL_BORDER)

        # ── Judul panel ──────────────────────────────────────────────────────
        t = self.font_sedang.render("KONTROL", True, PUTIH)
        self.layar.blit(t, (PANEL_X + 20, PANEL_Y + 16))

        # Sub-label keyboard shortcut
        hints = "SPACE · D · S · A · R"
        ht = self.font_badge.render(hints, True, ABU_MUDA)
        self.layar.blit(ht, (PANEL_X + 20, PANEL_Y + 42))

        pygame.draw.line(self.layar, PANEL_BORDER,
                         (PANEL_X + 16, PANEL_Y + 62),
                         (PANEL_X + PANEL_W - 16, PANEL_Y + 62), 1)

        # ── Tombol ───────────────────────────────────────────────────────────
        for tb in self.semua_tombol:
            if tb is self.tombol_auto:
                tb.teks = ("⏸  Pause Auto" if self.auto_jalan
                           else "▶  Resume Auto")
            if tb is self.tombol_selesai:
                tb.disabled = (self.fsm.state != State.DARURAT)
            else:
                tb.disabled = False
            tb.gambar(self.layar, self.font_kecil)

        # ── Divider sebelum log ───────────────────────────────────────────────
        LOG_TOP = 500
        pygame.draw.line(self.layar, PANEL_BORDER,
                         (PANEL_X + 16, LOG_TOP),
                         (PANEL_X + PANEL_W - 16, LOG_TOP), 1)

        t = self.font_badge.render("LOG TRANSISI", True, PUTIH_REDUP)
        self.layar.blit(t, (PANEL_X + 20, LOG_TOP + 8))

        # Log baris
        log_items = self.log[-9:]
        for i, baris in enumerate(log_items):
            is_last  = (i == len(log_items) - 1)
            warna_ln = PUTIH if is_last else PUTIH_REDUP
            surf = self.font_mono.render(baris[:50], True, warna_ln)
            self.layar.blit(surf, (PANEL_X + 20, LOG_TOP + 26 + i * 16))

    # ── Tabel transisi FSM ────────────────────────────────────────────────────

    def gambar_tabel_transisi(self):
        TX = 30
        TY = 590    # mulai dari bawah area lampu

        # Card background
        card_rect = pygame.Rect(TX - 8, TY - 8, 400, 120)
        draw_rounded_rect(self.layar, CARD_BG, card_rect, 10, PANEL_BORDER)

        t = self.font_badge.render("TABEL TRANSISI FSM", True, PUTIH_REDUP)
        self.layar.blit(t, (TX, TY))

        baris_data = [
            ("MERAH + timer",          "→ KUNING→Hijau"),
            ("KUNING + timer",         "→ HIJAU / MERAH"),
            ("HIJAU + timer",          "→ KUNING→Merah"),
            ("* + darurat_aktif",      "→ DARURAT"),
            ("DARURAT + selesai",      "→ MERAH"),
        ]

        state_skrg = self.fsm.state
        highlight_map = {
            0: state_skrg == State.MERAH,
            1: state_skrg in (State.KUNING_KE_HIJAU, State.KUNING_KE_MERAH),
            2: state_skrg == State.HIJAU,
            3: state_skrg != State.DARURAT,
            4: state_skrg == State.DARURAT,
        }

        for i, (kiri, kanan) in enumerate(baris_data):
            warna_b = KUNING_NYALA if highlight_map[i] else PUTIH_REDUP
            row_text = f"  {kiri:<28} {kanan}"
            sk = self.font_mono.render(row_text, True, warna_b)
            self.layar.blit(sk, (TX, TY + 16 + i * 18))

    # ── Header ────────────────────────────────────────────────────────────────

    def gambar_header(self):
        # Bar header tipis
        header_rect = pygame.Rect(0, 0, LEBAR, 58)
        draw_rounded_rect(self.layar, PANEL_BG, header_rect, 0, PANEL_BORDER)
        pygame.draw.line(self.layar, PANEL_BORDER, (0, 57), (LEBAR, 57), 1)

        t = self.font_judul.render(
            "SIMULASI FSM  –  Lampu Lalu Lintas Cerdas", True, PUTIH)
        self.layar.blit(t, t.get_rect(midleft=(24, 28)))

        mode_str   = "● AUTO" if self.auto_jalan else "● MANUAL"
        mode_warna = HIJAU_NYALA if self.auto_jalan else KUNING_NYALA
        ms = self.font_kecil.render(mode_str, True, mode_warna)
        self.layar.blit(ms, ms.get_rect(midright=(LEBAR - 20, 28)))

    # ── Loop utama ────────────────────────────────────────────────────────────

    def jalankan(self):
        while True:
            mouse_pos = pygame.mouse.get_pos()

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()

                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    if self.tombol_next.diklik(mouse_pos):
                        self.auto_jalan = False
                        self.kirim(Event.TIMER_HABIS)
                    elif self.tombol_auto.diklik(mouse_pos):
                        self.auto_jalan = not self.auto_jalan
                        if self.auto_jalan:
                            self.waktu_masuk_state = time.time()
                    elif self.tombol_darurat.diklik(mouse_pos):
                        self.kirim(Event.DARURAT_AKTIF)
                    elif self.tombol_selesai.diklik(mouse_pos):
                        self.kirim(Event.DARURAT_SELESAI)
                    elif self.tombol_reset.diklik(mouse_pos):
                        self._reset()

                if event.type == pygame.KEYDOWN:
                    if   event.key == pygame.K_SPACE: self.kirim(Event.TIMER_HABIS)
                    elif event.key == pygame.K_d:     self.kirim(Event.DARURAT_AKTIF)
                    elif event.key == pygame.K_s:     self.kirim(Event.DARURAT_SELESAI)
                    elif event.key == pygame.K_r:     self._reset()
                    elif event.key == pygame.K_a:
                        self.auto_jalan = not self.auto_jalan
                        if self.auto_jalan:
                            self.waktu_masuk_state = time.time()

            for tb in self.semua_tombol:
                tb.cek_hover(mouse_pos)

            self.cek_auto_timer()
            self.update_kedip()

            # Render
            self.layar.fill(BG)
            self.gambar_header()
            self.gambar_lampu()
            self.gambar_info_state()
            self.gambar_tabel_transisi()
            self.gambar_panel_kanan()

            pygame.display.flip()
            self.clock.tick(FPS)

    def _reset(self):
        self.fsm               = TrafficLightFSM(state_awal=State.MERAH)
        self.log               = ["[RESET] State awal: MERAH"]
        self.auto_jalan        = True
        self.waktu_masuk_state = time.time()


# ── Entry point ───────────────────────────────────────────────────────────────

if __name__ == "__main__":
    app = AplikasiSimulasi()
    app.jalankan()
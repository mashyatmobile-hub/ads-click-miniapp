#!/usr/bin/env python3
"""Real Income US - Telegram Mini App backend (Python stdlib only).

Serves index.html + JSON API, SQLite storage (miniapp.db).
Run:  python3 server.py [port]     (default 8080)

TODO before public launch:
  - validate_init_data(): verify Telegram initData HMAC signature with the
    bot token (see function below) and reject requests that fail.
  - Serve behind public HTTPS (Telegram Mini Apps require HTTPS).
"""
import os, sys, json, time, sqlite3, hashlib, hmac, base64
from datetime import date
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs, parse_qsl

BASE = os.path.dirname(os.path.abspath(__file__))
INDEX_HTML_B64 = "PCFET0NUWVBFIGh0bWw+CjxodG1sIGxhbmc9ImJuIj4KPGhlYWQ+CjxtZXRhIGNoYXJzZXQ9IlVURi04Ij4KPG1ldGEgbmFtZT0idmlld3BvcnQiIGNvbnRlbnQ9IndpZHRoPWRldmljZS13aWR0aCwgaW5pdGlhbC1zY2FsZT0xLCBtYXhpbXVtLXNjYWxlPTEsIHVzZXItc2NhbGFibGU9bm8iPgo8dGl0bGU+QWRzIENsaWNrPC90aXRsZT4KPHNjcmlwdCBzcmM9Imh0dHBzOi8vdGVsZWdyYW0ub3JnL2pzL3RlbGVncmFtLXdlYi1hcHAuanMiPjwvc2NyaXB0Pgo8c3R5bGU+CiAgKntib3gtc2l6aW5nOmJvcmRlci1ib3g7bWFyZ2luOjA7cGFkZGluZzowOy13ZWJraXQtdGFwLWhpZ2hsaWdodC1jb2xvcjp0cmFuc3BhcmVudH0KICBib2R5e2ZvbnQtZmFtaWx5OnN5c3RlbS11aSwtYXBwbGUtc3lzdGVtLCJTZWdvZSBVSSIsUm9ib3RvLCJOb3RvIFNhbnMgQmVuZ2FsaSIsc2Fucy1zZXJpZjsKICAgICAgIGJhY2tncm91bmQ6I2YyZjdmMjtjb2xvcjojMTczMDFiO3BhZGRpbmctYm90dG9tOjkycHh9CiAgLnRvcGJhcntwb3NpdGlvbjpzdGlja3k7dG9wOjA7ei1pbmRleDoxMDtiYWNrZ3JvdW5kOiNmZmY7ZGlzcGxheTpmbGV4O2FsaWduLWl0ZW1zOmNlbnRlcjsKICAgICAgICAgIGdhcDoxMHB4O3BhZGRpbmc6MTBweCAxNHB4O2JveC1zaGFkb3c6MCAxcHggNnB4IHJnYmEoMCwwLDAsLjA2KX0KICAuYXZhdGFye3dpZHRoOjQycHg7aGVpZ2h0OjQycHg7Ym9yZGVyLXJhZGl1czo1MCU7YmFja2dyb3VuZDojMmU3ZDMyO2NvbG9yOiNmZmY7CiAgICAgICAgICBkaXNwbGF5OmZsZXg7YWxpZ24taXRlbXM6Y2VudGVyO2p1c3RpZnktY29udGVudDpjZW50ZXI7Zm9udC13ZWlnaHQ6NzAwO2ZvbnQtc2l6ZToxOHB4fQogIC50b3BiYXIgLndob3tmbGV4OjE7bWluLXdpZHRoOjB9CiAgLnRvcGJhciAudW5hbWV7Zm9udC13ZWlnaHQ6NzAwO3doaXRlLXNwYWNlOm5vd3JhcDtvdmVyZmxvdzpoaWRkZW47dGV4dC1vdmVyZmxvdzplbGxpcHNpc30KICAucGlsbHtkaXNwbGF5OmlubGluZS1ibG9jaztiYWNrZ3JvdW5kOiNlOGY1ZTk7Y29sb3I6IzJlN2QzMjtib3JkZXItcmFkaXVzOjk5OXB4OwogICAgICAgIHBhZGRpbmc6MnB4IDEwcHg7Zm9udC13ZWlnaHQ6NzAwO2ZvbnQtc2l6ZToxM3B4O21hcmdpbi10b3A6MnB4fQogIC5wYWdle2Rpc3BsYXk6bm9uZTtwYWRkaW5nOjE0cHh9CiAgLnBhZ2UuYWN0aXZle2Rpc3BsYXk6YmxvY2t9CiAgLmNhcmR7YmFja2dyb3VuZDojZmZmO2JvcmRlci1yYWRpdXM6MThweDtwYWRkaW5nOjE2cHg7bWFyZ2luLWJvdHRvbToxNHB4OwogICAgICAgIGJveC1zaGFkb3c6MCAycHggMTBweCByZ2JhKDQ2LDEyNSw1MCwuMDgpfQogIC5oZXJve2JhY2tncm91bmQ6bGluZWFyLWdyYWRpZW50KDEzNWRlZywjNDNhMDQ3LCMxYjVlMjApO2NvbG9yOiNmZmY7Ym9yZGVyLXJhZGl1czoyMnB4OwogICAgICAgIHBhZGRpbmc6MjBweDttYXJnaW4tYm90dG9tOjE0cHg7cG9zaXRpb246cmVsYXRpdmU7b3ZlcmZsb3c6aGlkZGVufQogIC5oZXJvIC5sYWJlbHtvcGFjaXR5Oi45O2ZvbnQtc2l6ZToxNHB4fQogIC5oZXJvIC5hbW91bnR7Zm9udC1zaXplOjQycHg7Zm9udC13ZWlnaHQ6ODAwO2xpbmUtaGVpZ2h0OjEuMTV9CiAgLmhlcm8gLnVzZHtkaXNwbGF5OmlubGluZS1ibG9jaztiYWNrZ3JvdW5kOnJnYmEoMCwwLDAsLjI1KTtib3JkZXItcmFkaXVzOjk5OXB4OwogICAgICAgICAgICAgcGFkZGluZzozcHggMTJweDtmb250LXNpemU6MTNweDttYXJnaW46NnB4IDAgMTZweH0KICAuaGVybyAuYmlyZHtwb3NpdGlvbjphYnNvbHV0ZTtyaWdodDoxNHB4O3RvcDoxNnB4O2ZvbnQtc2l6ZTo1NHB4fQogIC5idG5yb3d7ZGlzcGxheTpmbGV4O2dhcDoxMHB4fQogIC5idG57ZmxleDoxO2JvcmRlcjowO2JvcmRlci1yYWRpdXM6MTRweDtwYWRkaW5nOjE0cHg7Zm9udC1zaXplOjE2cHg7Zm9udC13ZWlnaHQ6NzAwO2N1cnNvcjpwb2ludGVyfQogIC5idG4tbGlnaHR7YmFja2dyb3VuZDojZmZmO2NvbG9yOiMxNzMwMWJ9CiAgLmJ0bi1kYXJre2JhY2tncm91bmQ6IzEyM2QxNztjb2xvcjojZmZmfQogIC5idG4tZ3JlZW57YmFja2dyb3VuZDojMmU3ZDMyO2NvbG9yOiNmZmY7d2lkdGg6MTAwJX0KICAuYnRuOmRpc2FibGVke29wYWNpdHk6LjQ1fQogIC5ncmlkMntkaXNwbGF5OmdyaWQ7Z3JpZC10ZW1wbGF0ZS1jb2x1bW5zOjFmciAxZnI7Z2FwOjEycHg7bWFyZ2luLWJvdHRvbToxNHB4fQogIC5ncmlkM3tkaXNwbGF5OmdyaWQ7Z3JpZC10ZW1wbGF0ZS1jb2x1bW5zOjFmciAxZnIgMWZyO2dhcDoxMHB4O21hcmdpbi1ib3R0b206MTRweH0KICAuc3RhdHtiYWNrZ3JvdW5kOiNmZmY7Ym9yZGVyLXJhZGl1czoxNnB4O3BhZGRpbmc6MTRweCAxMHB4O3RleHQtYWxpZ246Y2VudGVyOwogICAgICAgIGJveC1zaGFkb3c6MCAycHggMTBweCByZ2JhKDQ2LDEyNSw1MCwuMDgpO2JvcmRlci10b3A6NHB4IHNvbGlkICM2NmJiNmF9CiAgLnN0YXQgLmljb3tmb250LXNpemU6MjZweH0KICAuc3RhdCAuY2Fwe2NvbG9yOiM1YjcyNjA7Zm9udC1zaXplOjEzcHg7bWFyZ2luOjRweCAwfQogIC5zdGF0IC52YWx7Y29sb3I6IzJlN2QzMjtmb250LXdlaWdodDo4MDA7Zm9udC1zaXplOjE5cHh9CiAgLnJvd2NhcmR7ZGlzcGxheTpmbGV4O2FsaWduLWl0ZW1zOmNlbnRlcjtnYXA6MTJweH0KICAucm93Y2FyZCAuZ3Jvd3tmbGV4OjF9CiAgLnJvd2NhcmQgaDN7Zm9udC1zaXplOjE2cHh9CiAgLm11dGVke2NvbG9yOiM1YjcyNjA7Zm9udC1zaXplOjEzcHh9CiAgLmdyZWVue2NvbG9yOiMyZTdkMzI7Zm9udC13ZWlnaHQ6ODAwfQogIC5hZGNhcmQgLmhlYWR7ZGlzcGxheTpmbGV4O2FsaWduLWl0ZW1zOmNlbnRlcjtnYXA6MTJweDttYXJnaW4tYm90dG9tOjEwcHh9CiAgLmFkbG9nb3t3aWR0aDo0NnB4O2hlaWdodDo0NnB4O2JvcmRlci1yYWRpdXM6MTJweDtiYWNrZ3JvdW5kOiNlOGY1ZTk7ZGlzcGxheTpmbGV4OwogICAgICAgICAgYWxpZ24taXRlbXM6Y2VudGVyO2p1c3RpZnktY29udGVudDpjZW50ZXI7Zm9udC1zaXplOjI0cHh9CiAgLmJhcntoZWlnaHQ6MTBweDtiYWNrZ3JvdW5kOiNlMGU4ZTA7Ym9yZGVyLXJhZGl1czo5OTlweDtvdmVyZmxvdzpoaWRkZW47bWFyZ2luOjhweCAwIDEycHh9CiAgLmJhcj5pe2Rpc3BsYXk6YmxvY2s7aGVpZ2h0OjEwMCU7YmFja2dyb3VuZDpsaW5lYXItZ3JhZGllbnQoOTBkZWcsIzY2YmI2YSwjMmU3ZDMyKTtib3JkZXItcmFkaXVzOjk5OXB4fQogIC50YXNrY2FyZCBoM3ttYXJnaW4tYm90dG9tOjRweH0KICAudGFza2NhcmQgYXtjb2xvcjojMmU3ZDMyO2ZvbnQtd2VpZ2h0OjcwMDt3b3JkLWJyZWFrOmJyZWFrLWFsbH0KICB0ZXh0YXJlYSxpbnB1dCxzZWxlY3R7d2lkdGg6MTAwJTtib3JkZXI6MS41cHggc29saWQgI2NmZTNkMDtib3JkZXItcmFkaXVzOjEycHg7cGFkZGluZzoxMnB4OwogICAgICAgIGZvbnQtc2l6ZToxNXB4O21hcmdpbjo4cHggMCAxMnB4O2JhY2tncm91bmQ6I2ZiZmVmYjtmb250LWZhbWlseTppbmhlcml0fQogIC5tZXRob2Rze2Rpc3BsYXk6Z3JpZDtncmlkLXRlbXBsYXRlLWNvbHVtbnM6MWZyIDFmciAxZnI7Z2FwOjEwcHg7bWFyZ2luOjEwcHggMCAxNHB4fQogIC5tZXRob2R7Ym9yZGVyOjJweCBzb2xpZCAjY2ZlM2QwO2JvcmRlci1yYWRpdXM6MTRweDtwYWRkaW5nOjE0cHggNnB4O3RleHQtYWxpZ246Y2VudGVyOwogICAgICAgICAgY3Vyc29yOnBvaW50ZXI7Zm9udC13ZWlnaHQ6NzAwO2JhY2tncm91bmQ6I2ZmZn0KICAubWV0aG9kLnNlbHtib3JkZXItY29sb3I6IzJlN2QzMjtiYWNrZ3JvdW5kOiNlOGY1ZTk7Y29sb3I6IzJlN2QzMn0KICAucHJlc2V0c3tkaXNwbGF5OmZsZXg7Z2FwOjhweDtmbGV4LXdyYXA6d3JhcDttYXJnaW4tYm90dG9tOjZweH0KICAucHJlc2V0e2JvcmRlcjoxLjVweCBzb2xpZCAjYTVkNmE3O2NvbG9yOiMyZTdkMzI7YmFja2dyb3VuZDojZmZmO2JvcmRlci1yYWRpdXM6OTk5cHg7CiAgICAgICAgICBwYWRkaW5nOjdweCAxNnB4O2ZvbnQtd2VpZ2h0OjcwMDtjdXJzb3I6cG9pbnRlcn0KICAuY29uZHtkaXNwbGF5OmZsZXg7anVzdGlmeS1jb250ZW50OnNwYWNlLWJldHdlZW47cGFkZGluZzo5cHggMDtib3JkZXItYm90dG9tOjFweCBkYXNoZWQgI2RjZWJkZDtmb250LXNpemU6MTRweH0KICAucHJvZmlsZS1oZWFke3RleHQtYWxpZ246Y2VudGVyO2JhY2tncm91bmQ6I2VlZjdlZTtib3JkZXI6MXB4IHNvbGlkICNkN2VjZDh9CiAgLnByb2ZpbGUtaGVhZCAuYXZhdGFye3dpZHRoOjg0cHg7aGVpZ2h0Ojg0cHg7Zm9udC1zaXplOjM0cHg7bWFyZ2luOjZweCBhdXRvIDEwcHg7Ym9yZGVyOjRweCBzb2xpZCAjNjZiYjZhfQogIC5ydWxlcyBsaXttYXJnaW46MCAwIDlweCAxOHB4O2xpbmUtaGVpZ2h0OjEuNTU7Zm9udC1zaXplOjE0cHh9CiAgLnRhYmJhcntwb3NpdGlvbjpmaXhlZDtsZWZ0OjA7cmlnaHQ6MDtib3R0b206MDt6LWluZGV4OjIwO2JhY2tncm91bmQ6I2ZmZjtkaXNwbGF5OmZsZXg7CiAgICAgICAgICBib3gtc2hhZG93OjAgLTJweCAxMnB4IHJnYmEoMCwwLDAsLjA4KTtwYWRkaW5nOjZweCA0cHggY2FsYyg2cHggKyBlbnYoc2FmZS1hcmVhLWluc2V0LWJvdHRvbSkpfQogIC50YWJ7ZmxleDoxO2JhY2tncm91bmQ6bm9uZTtib3JkZXI6MDtjdXJzb3I6cG9pbnRlcjtjb2xvcjojNWI3MjYwO2ZvbnQtc2l6ZToxMnB4O2ZvbnQtd2VpZ2h0OjYwMDsKICAgICAgIGRpc3BsYXk6ZmxleDtmbGV4LWRpcmVjdGlvbjpjb2x1bW47YWxpZ24taXRlbXM6Y2VudGVyO2dhcDoycHg7cGFkZGluZzo0cHggMDtmb250LWZhbWlseTppbmhlcml0fQogIC50YWIgLmljb3tmb250LXNpemU6MjJweDtsaW5lLWhlaWdodDoxfQogIC50YWIuYWN0aXZle2NvbG9yOiMyZTdkMzJ9CiAgLnRhYi5jZW50ZXIgLmljb3t3aWR0aDo1NHB4O2hlaWdodDo1NHB4O21hcmdpbi10b3A6LTI2cHg7Ym9yZGVyLXJhZGl1czo1MCU7Y29sb3I6I2ZmZjtmb250LXNpemU6MjZweDsKICAgICAgIGJhY2tncm91bmQ6bGluZWFyLWdyYWRpZW50KDEzNWRlZywjNjZiYjZhLCMyZTdkMzIpO2Rpc3BsYXk6ZmxleDthbGlnbi1pdGVtczpjZW50ZXI7anVzdGlmeS1jb250ZW50OmNlbnRlcjsKICAgICAgIGJveC1zaGFkb3c6MCA2cHggMTZweCByZ2JhKDQ2LDEyNSw1MCwuNCk7Ym9yZGVyOjRweCBzb2xpZCAjZmZmfQogIC5tb2RhbHtwb3NpdGlvbjpmaXhlZDtpbnNldDowO2JhY2tncm91bmQ6cmdiYSgwLDAsMCwuNTUpO2Rpc3BsYXk6bm9uZTt6LWluZGV4OjUwOwogICAgICAgICBhbGlnbi1pdGVtczpjZW50ZXI7anVzdGlmeS1jb250ZW50OmNlbnRlcjtwYWRkaW5nOjIwcHh9CiAgLm1vZGFsLnNob3d7ZGlzcGxheTpmbGV4fQogIC5tb2RhbCAuYm94e2JhY2tncm91bmQ6I2ZmZjtib3JkZXItcmFkaXVzOjIwcHg7cGFkZGluZzoyNnB4O3RleHQtYWxpZ246Y2VudGVyO21heC13aWR0aDozNDBweDt3aWR0aDoxMDAlfQogIC5tb2RhbCAuYmlne2ZvbnQtc2l6ZTo1MnB4fQogIC50b2FzdHtwb3NpdGlvbjpmaXhlZDtsZWZ0OjUwJTt0cmFuc2Zvcm06dHJhbnNsYXRlWCgtNTAlKTtib3R0b206MTA0cHg7ei1pbmRleDo2MDtiYWNrZ3JvdW5kOiMxNzMwMWI7CiAgICAgICAgIGNvbG9yOiNmZmY7cGFkZGluZzoxMnB4IDE4cHg7Ym9yZGVyLXJhZGl1czoxMnB4O2ZvbnQtc2l6ZToxNHB4O2Rpc3BsYXk6bm9uZTttYXgtd2lkdGg6OTJ2dzt0ZXh0LWFsaWduOmNlbnRlcn0KICAudG9hc3Quc2hvd3tkaXNwbGF5OmJsb2NrfQogIGgyLnNlY3tmb250LXNpemU6MThweDttYXJnaW46NHB4IDJweCAxMnB4fQo8L3N0eWxlPgo8L2hlYWQ+Cjxib2R5PgoKPGRpdiBjbGFzcz0idG9wYmFyIj4KICA8ZGl2IGNsYXNzPSJhdmF0YXIiIGlkPSJ0b3BBdmF0YXIiPlI8L2Rpdj4KICA8ZGl2IGNsYXNzPSJ3aG8iPgogICAgPGRpdiBjbGFzcz0idW5hbWUiIGlkPSJ0b3BOYW1lIj5BZHMgQ2xpY2s8L2Rpdj4KICAgIDxzcGFuIGNsYXNzPSJwaWxsIiBpZD0idG9wQmFsYW5jZSI+4KezIDAuMDAgKCQwLjAwMDApPC9zcGFuPgogIDwvZGl2PgogIDxkaXYgc3R5bGU9ImZvbnQtc2l6ZToyMnB4Ij7wn5SUPC9kaXY+CjwvZGl2PgoKPCEtLSDgprngp4vgpq4gLS0+CjxzZWN0aW9uIGNsYXNzPSJwYWdlIGFjdGl2ZSIgaWQ9InBhZ2UtaG9tZSI+CiAgPGRpdiBjbGFzcz0iaGVybyI+CiAgICA8ZGl2IGNsYXNzPSJiaXJkIj7wn6acPC9kaXY+CiAgICA8ZGl2IGNsYXNzPSJsYWJlbCI+4KaG4Kaq4Kao4Ka+4KawIOCmruCni+CmnyDgpobgpq/gprw8L2Rpdj4KICAgIDxkaXYgY2xhc3M9ImFtb3VudCIgaWQ9ImhvbWVCYWxhbmNlIj7gp7MgMC4wMDwvZGl2PgogICAgPHNwYW4gY2xhc3M9InVzZCIgaWQ9ImhvbWVVc2QiPlVTRCAoJDAuMDAwMCk8L3NwYW4+CiAgICA8ZGl2IGNsYXNzPSJidG5yb3ciPgogICAgICA8YnV0dG9uIGNsYXNzPSJidG4gYnRuLWxpZ2h0IiBvbmNsaWNrPSJnbygndGFza3MnKSI+4pqhIOCmleCmvuCmnCDgppXgprDgp4Hgpqg8L2J1dHRvbj4KICAgICAgPGJ1dHRvbiBjbGFzcz0iYnRuIGJ0bi1kYXJrIiBvbmNsaWNrPSJnbygnd2FsbGV0JykiPvCfkrUg4Kaf4Ka+4KaV4Ka+IOCmpOCngeCmsuCngeCmqDwvYnV0dG9uPgogICAgPC9kaXY+CiAgPC9kaXY+CiAgPGRpdiBjbGFzcz0iZ3JpZDIiPgogICAgPGRpdiBjbGFzcz0ic3RhdCI+PGRpdiBjbGFzcz0iaWNvIj7wn5GlPC9kaXY+PGRpdiBjbGFzcz0iY2FwIj7gpq7gp4vgpp8g4Kaw4KeH4Kar4Ka+4KawPC9kaXY+PGRpdiBjbGFzcz0idmFsIiBpZD0iaG9tZVJlZiI+MDwvZGl2PjwvZGl2PgogICAgPGRpdiBjbGFzcz0ic3RhdCI+PGRpdiBjbGFzcz0iaWNvIj7wn5OIPC9kaXY+PGRpdiBjbGFzcz0iY2FwIj7gpobgppzgppXgp4fgprAg4KaF4KeN4Kav4Ka+4KahIOCmreCmv+CmiTwvZGl2PjxkaXYgY2xhc3M9InZhbCIgaWQ9ImhvbWVBZHMiPjA8L2Rpdj48L2Rpdj4KICA8L2Rpdj4KICA8ZGl2IGNsYXNzPSJjYXJkIHJvd2NhcmQiIG9uY2xpY2s9ImNvcHlSZWYoKSIgc3R5bGU9ImN1cnNvcjpwb2ludGVyIj4KICAgIDxkaXYgc3R5bGU9ImZvbnQtc2l6ZTozMHB4Ij7wn6eR4oCN8J+kneKAjfCfp5E8L2Rpdj4KICAgIDxkaXYgY2xhc3M9Imdyb3ciPjxoMz7gpqzgpqjgp43gpqfgp4Hgpqbgp4fgprAg4Kaw4KeH4Kar4Ka+4KawIOCmleCmsOCngeCmqDwvaDM+CiAgICAgIDxkaXYgY2xhc3M9Im11dGVkIj7gpqrgp43gprDgpqTgpr8g4Kaw4KeH4Kar4Ka+4Kaw4KeHIDxzcGFuIGNsYXNzPSJncmVlbiI+4KezMjA8L3NwYW4+IOCmrOCni+CmqOCmvuCmuCDigJQg4Kay4Ka/4KaC4KaVIOCmleCmquCmvyDgppXgprDgpqTgp4cg4Kaf4KeN4Kav4Ka+4KaqIOCmleCmsOCngeCmqDwvZGl2PjwvZGl2PgogICAgPGRpdiBjbGFzcz0iZ3JlZW4iIHN0eWxlPSJmb250LXNpemU6MjJweCI+4oC6PC9kaXY+CiAgPC9kaXY+CiAgPGRpdiBjbGFzcz0iY2FyZCI+CiAgICA8aDM+8J+OryDgprDgp4fgpqvgpr7gprAg4Kaf4Ka+4Kaw4KeN4KaX4KeH4KafIOCmsOCmv+Cmk+Cmr+CmvOCmvuCmsOCnjeCmoTwvaDM+CiAgICA8cCBjbGFzcz0ibXV0ZWQiIHN0eWxlPSJtYXJnaW4tdG9wOjZweCI+4Ken4KemIOCmnOCmqCDgprDgp4fgpqvgpr7gprAg4Kaq4KeC4Kaw4KajIOCmleCmsOCmsuCnh+CmhyDgpongpofgpqXgpqHgp43gprAg4KaG4Kao4Kay4KaVIOCmueCmrOCnh+ClpCDgpqrgp43gprDgpqTgpr8g4Kaw4KeH4Kar4Ka+4Kaw4KeHIOCnszIwIOCmrOCni+CmqOCmvuCmuCDgprjgprDgpr7gprjgprDgpr8g4Kas4KeN4Kav4Ka+4Kay4KeH4Kao4KeN4Ka44KeHIOCmr+Cni+CmlyDgprngpq/gprzgpaQ8L3A+CiAgICA8ZGl2IGNsYXNzPSJiYXIiPjxpIGlkPSJyZWZCYXIiIHN0eWxlPSJ3aWR0aDowJSI+PC9pPjwvZGl2PgogICAgPGRpdiBjbGFzcz0ibXV0ZWQiIGlkPSJyZWZQcm9ncmVzcyI+MCAvIDEwIOCmsOCnh+Cmq+CmvuCmsDwvZGl2PgogIDwvZGl2Pgo8L3NlY3Rpb24+Cgo8IS0tIOCmheCnjeCmr+CmvuCmoSAtLT4KPHNlY3Rpb24gY2xhc3M9InBhZ2UiIGlkPSJwYWdlLWFkcyI+CiAgPGgyIGNsYXNzPSJzZWMiPvCfk7og4KaF4KeN4Kav4Ka+4KahIOCmpuCnh+CmluCnhyDgpobgpq/gprwg4KaV4Kaw4KeB4KaoPC9oMj4KICA8ZGl2IGlkPSJhZExpc3QiPjwvZGl2PgogIDxwIGNsYXNzPSJtdXRlZCI+4Kaq4KeN4Kaw4Kak4Ka/4Kaf4Ka/IOCmheCnjeCmr+CmvuCmoSDgprjgpq7gp43gpqrgp4LgprDgp43gpqMg4Kam4KeH4KaW4Kay4KeHIOCnszEuMDAg4Kas4KeN4Kav4Ka+4Kay4KeH4Kao4KeN4Ka44KeHIOCmr+Cni+CmlyDgprngpqzgp4fgpaQg4Kam4KeI4Kao4Ka/4KaVIOCmsuCmv+CmruCmv+CmnyDgprbgp4fgprcg4Ka54Kay4KeHIOCmquCmsOCnh+CmsCDgpqbgpr/gpqgg4KaG4Kas4Ka+4KawIOCmpuCnh+CmluCmpOCnhyDgpqrgpr7gprDgpqzgp4fgpqjgpaQ8L3A+Cjwvc2VjdGlvbj4KCjwhLS0g4KaV4Ka+4KacIC0tPgo8c2VjdGlvbiBjbGFzcz0icGFnZSIgaWQ9InBhZ2UtdGFza3MiPgogIDxoMiBjbGFzcz0ic2VjIj7wn46vIOCmruCmvuCmh+CmleCnjeCmsOCniyDgppXgpr7gppw8L2gyPgogIDxkaXYgaWQ9InRhc2tMaXN0Ij48cCBjbGFzcz0ibXV0ZWQiPuCmleCmvuCmnCDgprLgp4vgpqEg4Ka54Kaa4KeN4Kab4KeHLi4uPC9wPjwvZGl2Pgo8L3NlY3Rpb24+Cgo8IS0tIOCmk+Cmr+CmvOCmvuCmsuCnh+CmnyAtLT4KPHNlY3Rpb24gY2xhc3M9InBhZ2UiIGlkPSJwYWdlLXdhbGxldCI+CiAgPGgyIGNsYXNzPSJzZWMiPvCfkZsg4KaT4Kav4Ka84Ka+4Kay4KeH4KafPC9oMj4KICA8ZGl2IGNsYXNzPSJjYXJkIj4KICAgIDxkaXYgY2xhc3M9ImNvbmQiPjxzcGFuPuCmruCni+CmnyDgpqzgp43gpq/gpr7gprLgp4fgpqjgp43gprg8L3NwYW4+PGIgY2xhc3M9ImdyZWVuIiBpZD0id2FsQmFsYW5jZSI+4KezIDAuMDA8L2I+PC9kaXY+CiAgICA8ZGl2IGNsYXNzPSJjb25kIj48c3Bhbj7gprjgprDgp43gpqzgpqjgpr/gpq7gp43gpqgg4KaJ4KaH4Kal4Kah4KeN4KawPC9zcGFuPjxiPuCnszMwMDwvYj48L2Rpdj4KICAgIDxkaXYgY2xhc3M9ImNvbmQiPjxzcGFuPuCmsOCnh+Cmq+CmvuCmsCDgprbgprDgp43gpqQgKOCmleCmruCmquCmleCnjeCmt+CnhyDgp6fgp6Yg4Kac4KaoKTwvc3Bhbj48YiBpZD0id2FsUmVmIj4wIC8gMTA8L2I+PC9kaXY+CiAgPC9kaXY+CiAgPGRpdiBjbGFzcz0iY2FyZCI+CiAgICA8aDM+4Kaq4KeH4Kau4KeH4Kao4KeN4KafIOCmruCnh+CmpeCmoTwvaDM+CiAgICA8ZGl2IGNsYXNzPSJtZXRob2RzIj4KICAgICAgPGRpdiBjbGFzcz0ibWV0aG9kIHNlbCIgZGF0YS1tPSJia2FzaCIgb25jbGljaz0icGlja01ldGhvZCh0aGlzKSI+8J+TsTxicj5iS2FzaDwvZGl2PgogICAgICA8ZGl2IGNsYXNzPSJtZXRob2QiIGRhdGEtbT0ibmFnYWQiIG9uY2xpY2s9InBpY2tNZXRob2QodGhpcykiPvCfk7I8YnI+TmFnYWQ8L2Rpdj4KICAgICAgPGRpdiBjbGFzcz0ibWV0aG9kIiBkYXRhLW09ImJpbmFuY2UiIG9uY2xpY2s9InBpY2tNZXRob2QodGhpcykiPvCfqpk8YnI+QmluYW5jZSBVU0RUPC9kaXY+CiAgICA8L2Rpdj4KICAgIDxsYWJlbCBjbGFzcz0ibXV0ZWQiIGlkPSJhY2NMYWJlbCI+Ykthc2gg4Kao4Kau4KeN4Kas4KawPC9sYWJlbD4KICAgIDxpbnB1dCBpZD0iYWNjSW5wdXQiIHBsYWNlaG9sZGVyPSIwMVhYWFhYWFhYWCIgaW5wdXRtb2RlPSJ0ZWwiPgogICAgPGxhYmVsIGNsYXNzPSJtdXRlZCI+4Kaq4Kaw4Ka/4Kau4Ka+4KajICjgpp/gpr7gppXgpr4pPC9sYWJlbD4KICAgIDxkaXYgY2xhc3M9InByZXNldHMiPgogICAgICA8YnV0dG9uIGNsYXNzPSJwcmVzZXQiIG9uY2xpY2s9InNldEFtdCgzMDApIj7gp7MzMDA8L2J1dHRvbj4KICAgICAgPGJ1dHRvbiBjbGFzcz0icHJlc2V0IiBvbmNsaWNrPSJzZXRBbXQoNTAwKSI+4KezNTAwPC9idXR0b24+CiAgICAgIDxidXR0b24gY2xhc3M9InByZXNldCIgb25jbGljaz0ic2V0QW10KDEwMDApIj7gp7MxMDAwPC9idXR0b24+CiAgICA8L2Rpdj4KICAgIDxpbnB1dCBpZD0iYW10SW5wdXQiIHR5cGU9Im51bWJlciIgcGxhY2Vob2xkZXI9IjMwMCI+CiAgICA8YnV0dG9uIGNsYXNzPSJidG4gYnRuLWdyZWVuIiBvbmNsaWNrPSJ3aXRoZHJhdygpIj7wn5K1IOCmieCmh+CmpeCmoeCnjeCmsCDgppXgprDgp4Hgpqg8L2J1dHRvbj4KICA8L2Rpdj4KPC9zZWN0aW9uPgoKPCEtLSDgpqrgp43gprDgp4vgpqvgpr7gpofgprIgLS0+CjxzZWN0aW9uIGNsYXNzPSJwYWdlIiBpZD0icGFnZS1wcm9maWxlIj4KICA8ZGl2IGNsYXNzPSJjYXJkIHByb2ZpbGUtaGVhZCI+CiAgICA8ZGl2IGNsYXNzPSJhdmF0YXIiIGlkPSJwcm9mQXZhdGFyIj5SPC9kaXY+CiAgICA8aDIgaWQ9InByb2ZOYW1lIj7gpqzgp43gpq/gpqzgprngpr7gprDgppXgpr7gprDgp4A8L2gyPgogICAgPGRpdiBjbGFzcz0iZ3JlZW4iIGlkPSJwcm9mVXNlciI+QHVzZXJuYW1lPC9kaXY+CiAgICA8ZGl2IHN0eWxlPSJtYXJnaW4tdG9wOjEwcHgiPjxzcGFuIGNsYXNzPSJwaWxsIiBpZD0icHJvZklkIj7gpobgpofgpqHgpr86IOKAlDwvc3Bhbj48L2Rpdj4KICA8L2Rpdj4KICA8ZGl2IGNsYXNzPSJncmlkMyI+CiAgICA8ZGl2IGNsYXNzPSJzdGF0Ij48ZGl2IGNsYXNzPSJpY28iPvCfkrA8L2Rpdj48ZGl2IGNsYXNzPSJjYXAiPuCmruCni+CmnyDgpqzgp43gpq/gpr7gprLgp4fgpqjgp43gprg8L2Rpdj48ZGl2IGNsYXNzPSJ2YWwiIGlkPSJzdEJhbCI+4KezMDwvZGl2PjwvZGl2PgogICAgPGRpdiBjbGFzcz0ic3RhdCI+PGRpdiBjbGFzcz0iaWNvIj7wn5K1PC9kaXY+PGRpdiBjbGFzcz0iY2FwIj7gpp/gp4vgpp/gpr7gprIg4Kah4Kay4Ka+4KawPC9kaXY+PGRpdiBjbGFzcz0idmFsIiBpZD0ic3RVc2QiPiQwPC9kaXY+PC9kaXY+CiAgICA8ZGl2IGNsYXNzPSJzdGF0Ij48ZGl2IGNsYXNzPSJpY28iPvCfkaU8L2Rpdj48ZGl2IGNsYXNzPSJjYXAiPuCmn+Cni+Cmn+CmvuCmsiDgprDgp4fgpqvgpr7gprA8L2Rpdj48ZGl2IGNsYXNzPSJ2YWwiIGlkPSJzdFJlZiI+MDwvZGl2PjwvZGl2PgogICAgPGRpdiBjbGFzcz0ic3RhdCI+PGRpdiBjbGFzcz0iaWNvIj7wn46vPC9kaXY+PGRpdiBjbGFzcz0iY2FwIj7gpp/gp4vgpp/gpr7gprIg4Kaf4Ka+4Ka44KeN4KaVPC9kaXY+PGRpdiBjbGFzcz0idmFsIiBpZD0ic3RUYXNrIj4wPC9kaXY+PC9kaXY+CiAgICA8ZGl2IGNsYXNzPSJzdGF0Ij48ZGl2IGNsYXNzPSJpY28iPvCfkrM8L2Rpdj48ZGl2IGNsYXNzPSJjYXAiPuCmn+Cni+Cmn+CmvuCmsiDgpongpofgpqXgpqHgp43gprA8L2Rpdj48ZGl2IGNsYXNzPSJ2YWwiIGlkPSJzdFdkIj7gp7MwPC9kaXY+PC9kaXY+CiAgICA8ZGl2IGNsYXNzPSJzdGF0Ij48ZGl2IGNsYXNzPSJpY28iPvCfk7o8L2Rpdj48ZGl2IGNsYXNzPSJjYXAiPuCmn+Cni+Cmn+CmvuCmsiDgpqzgpr/gppzgp43gpp7gpr7gpqrgpqg8L2Rpdj48ZGl2IGNsYXNzPSJ2YWwiIGlkPSJzdEFkcyI+MDwvZGl2PjwvZGl2PgogIDwvZGl2PgogIDxkaXYgY2xhc3M9ImNhcmQiPgogICAgPGgzIHN0eWxlPSJtYXJnaW4tYm90dG9tOjEwcHgiPvCfk5Yg4KaV4Ka+4Kac4KeH4KawIOCmqOCmv+Cmr+CmvOCmriDgppMg4Ka24Kaw4KeN4Kak4Ka+4Kas4Kay4KeAPC9oMz4KICAgIDx1bCBjbGFzcz0icnVsZXMiPgogICAgICA8bGk+4Kaq4KeN4Kaw4Kak4Ka/4Kaf4Ka/IOCmheCnjeCmr+CmvuCmoSDgprjgpq7gp43gpqrgp4LgprDgp43gpqMg4Kam4KeH4KaW4Kay4KeH4KaHIOCnszEuMDAg4Kaq4Ka+4Kas4KeH4KaoLCDgpq7gpr7gpp3gpqrgpqXgp4cg4Kas4Kao4KeN4KanIOCmleCmsOCmsuCnhyDgpp/gpr7gppXgpr4g4Kav4KeL4KaXIOCmueCmrOCnhyDgpqjgpr7gpaQ8L2xpPgogICAgICA8bGk+4Kau4Ka+4KaH4KaV4KeN4Kaw4KeLIOCmleCmvuCmnOCnh+CmsCDgpqrgp43gprDgp4Hgpqsg4Ka44Kag4Ka/4KaVIOCmueCmpOCnhyDgprngpqzgp4c7IOCmreCngeCmsiDgpqzgpr4g4Kao4KaV4KayIOCmquCnjeCmsOCngeCmqyDgpqbgpr/gprLgp4cg4KaV4Ka+4KacIOCmrOCmvuCmpOCmv+CmsiDgprngpqzgp4fgpaQ8L2xpPgogICAgICA8bGk+4Ka44Kaw4KeN4Kas4Kao4Ka/4Kau4KeN4KaoIOCmieCmh+CmpeCmoeCnjeCmsCDgp7MzMDAg4KaP4Kas4KaCIOCmleCmruCmquCmleCnjeCmt+CnhyDgp6fgp6Yg4Kac4KaoIOCmsOCnh+Cmq+CmvuCmsCDgpqXgpr7gppXgpqTgp4cg4Ka54Kas4KeH4KWkPC9saT4KICAgICAgPGxpPuCmquCnjeCmsOCmpOCmvyDgprjgpqvgprIg4Kaw4KeH4Kar4Ka+4Kaw4KeHIOCnszIwIOCmrOCni+CmqOCmvuCmuCDgpqrgpr7gpqzgp4fgpqjgpaQg4Kao4Ka/4Kac4KeH4KawIOCmheCnjeCmr+CmvuCmleCmvuCmieCmqOCnjeCmnyDgpqbgpr/gpq/gprzgp4cg4Kao4Ka/4Kac4KeH4KaV4KeHIOCmsOCnh+Cmq+CmvuCmsCDgppXgprDgpr4g4Kav4Ka+4Kas4KeHIOCmqOCmvuClpDwvbGk+CiAgICAgIDxsaT7gpo/gppXgppzgpqgg4Kas4KeN4Kav4Kas4Ka54Ka+4Kaw4KaV4Ka+4Kaw4KeAIOCmj+CmleCmn+CmvyDgpoXgp43gpq/gpr7gppXgpr7gpongpqjgp43gpp/gpocg4Kas4KeN4Kav4Kas4Ka54Ka+4KawIOCmleCmsOCmpOCnhyDgpqrgpr7gprDgpqzgp4fgpqg7IOCmj+CmleCmvuCmp+Cmv+CmlSDgpoXgp43gpq/gpr7gppXgpr7gpongpqjgp43gpp8g4Kan4Kaw4Ka+IOCmquCmoeCmvOCmsuCnhyDgpqzgp43gpq/gpr7gprLgp4fgpqjgp43gprgg4Kas4Ka+4Kak4Ka/4KayIOCmueCmpOCnhyDgpqrgpr7gprDgp4fgpaQ8L2xpPgogICAgICA8bGk+4KaJ4KaH4Kal4Kah4KeN4KawIOCmsOCmv+CmleCni+Cmr+CmvOCnh+CmuOCnjeCmn+Cnh+CmsCDgpqrgprAg4KaF4KeN4Kav4Ka+4Kah4Kau4Ka/4KaoIOCmr+CmvuCmmuCmvuCmhyDgppXgprDgp4cgYkthc2gvTmFnYWQvQmluYW5jZS3gpo8g4Kaq4KeH4Kau4KeH4Kao4KeN4KafIOCmquCmvuCmoOCmvuCmrOCnh+ClpDwvbGk+CiAgICAgIDxsaT7gpq3gp4HgprIg4Kao4Kau4KeN4Kas4KawIOCmrOCmviDgpoXgp43gpq/gpr7gpqHgp43gprDgp4fgprgg4Kam4Ka/4Kay4KeHIOCmquCnh+CmruCnh+CmqOCnjeCmnyDgprngpr7gprDgpr7gprLgp4cg4KaV4Kaw4KeN4Kak4KeD4Kaq4KaV4KeN4Ka3IOCmpuCmvuCmr+CmvOCngCDgpqXgpr7gppXgpqzgp4cg4Kao4Ka+4KWkPC9saT4KICAgIDwvdWw+CiAgPC9kaXY+Cjwvc2VjdGlvbj4KCjxuYXYgY2xhc3M9InRhYmJhciI+CiAgPGJ1dHRvbiBjbGFzcz0idGFiIGFjdGl2ZSIgZGF0YS1wPSJob21lIiBvbmNsaWNrPSJnbygnaG9tZScpIj48c3BhbiBjbGFzcz0iaWNvIj7wn4+gPC9zcGFuPuCmueCni+CmrjwvYnV0dG9uPgogIDxidXR0b24gY2xhc3M9InRhYiIgZGF0YS1wPSJhZHMiIG9uY2xpY2s9ImdvKCdhZHMnKSI+PHNwYW4gY2xhc3M9ImljbyI+4pa277iPPC9zcGFuPuCmheCnjeCmr+CmvuCmoTwvYnV0dG9uPgogIDxidXR0b24gY2xhc3M9InRhYiBjZW50ZXIiIGRhdGEtcD0idGFza3MiIG9uY2xpY2s9ImdvKCd0YXNrcycpIj48c3BhbiBjbGFzcz0iaWNvIj7ih6o8L3NwYW4+4KaV4Ka+4KacPC9idXR0b24+CiAgPGJ1dHRvbiBjbGFzcz0idGFiIiBkYXRhLXA9IndhbGxldCIgb25jbGljaz0iZ28oJ3dhbGxldCcpIj48c3BhbiBjbGFzcz0iaWNvIj7wn5GbPC9zcGFuPuCmk+Cmr+CmvOCmvuCmsuCnh+CmnzwvYnV0dG9uPgogIDxidXR0b24gY2xhc3M9InRhYiIgZGF0YS1wPSJwcm9maWxlIiBvbmNsaWNrPSJnbygncHJvZmlsZScpIj48c3BhbiBjbGFzcz0iaWNvIj7wn5GkPC9zcGFuPuCmquCnjeCmsOCni+Cmq+CmvuCmh+CmsjwvYnV0dG9uPgo8L25hdj4KCjxkaXYgY2xhc3M9Im1vZGFsIiBpZD0iYWRNb2RhbCI+PGRpdiBjbGFzcz0iYm94Ij4KICA8ZGl2IGNsYXNzPSJiaWciPvCfk7o8L2Rpdj4KICA8aDMgaWQ9ImFkTW9kYWxUaXRsZSIgc3R5bGU9Im1hcmdpbjoxMHB4IDAiPuCmheCnjeCmr+CmvuCmoSDgpprgprLgppvgp4cuLi48L2gzPgogIDxwIGNsYXNzPSJtdXRlZCIgaWQ9ImFkTW9kYWxUZXh0Ij7gpoXgpqjgp4Hgppfgp43gprDgprkg4KaV4Kaw4KeHIOCmheCmquCnh+CmleCnjeCmt+CmviDgppXgprDgp4Hgpqg8L3A+CiAgPGRpdiBjbGFzcz0iYW1vdW50IGdyZWVuIiBpZD0iYWRDb3VudCIgc3R5bGU9ImZvbnQtc2l6ZTo0MHB4O2ZvbnQtd2VpZ2h0OjgwMDttYXJnaW46MTJweCAwIj41PC9kaXY+CjwvZGl2PjwvZGl2Pgo8ZGl2IGNsYXNzPSJ0b2FzdCIgaWQ9InRvYXN0Ij48L2Rpdj4KCjxzY3JpcHQ+Ci8qID09PT09IEFEIENPTkZJRzogZWtoYW5lIG5pamVyIGFkIG5ldHdvcmsgem9uZSBJRCBib3NhbyA9PT09PQogICBab25lIElEIGtoYWxpIHRoYWtsZSBkZW1vIGNvdW50ZG93biBkZWtoYWJlICh0ZXN0IG1vZGUpLgogICBNb25ldGFnOiB6b25lIGlkLCBHaWdhcHViOiBwcm9qZWN0IGlkLCBBZHNncmFtOiBibG9jayBpZCwgQWRzdGVycmE6IGRpcmVjdCBsaW5rICovCmNvbnN0IEFEX0NPTkZJRyA9IHsKICBtb25ldGFnOiAgeyB6b25lSWQ6ICIiIH0sCiAgZ2lnYXB1YjogIHsgem9uZUlkOiAiIiB9LAogIGFkc2dyYW06ICB7IHpvbmVJZDogIiIgfSwKICBhZHN0ZXJyYTogeyB6b25lSWQ6ICIiIH0KfTsKY29uc3QgQURfTkVUV09SS1MgPSBbCiAgeyBpZDoibW9uZXRhZyIsICBuYW1lOiJNb25ldGFnIiwgIGljb246IvCfn6IiIH0sCiAgeyBpZDoiZ2lnYXB1YiIsICBuYW1lOiJHaWdhcHViIiwgIGljb246IvCflLUiIH0sCiAgeyBpZDoiYWRzZ3JhbSIsICBuYW1lOiJBZHNncmFtIiwgIGljb246IvCfn6MiIH0sCiAgeyBpZDoiYWRzdGVycmEiLCBuYW1lOiJBZHN0ZXJyYSIsIGljb246IvCfn6AiIH0KXTsKY29uc3QgQk9UX1VTRVJOQU1FID0gIlJlYWxfSW5jb25lX1VTX2JvdCI7IC8vIG5vdHVuIGJvdCBob2xlIGVraGFuZSB1c2VybmFtZSBib2RsYW8KCmNvbnN0IHRnID0gd2luZG93LlRlbGVncmFtICYmIHdpbmRvdy5UZWxlZ3JhbS5XZWJBcHA7CmlmICh0ZykgeyB0Zy5yZWFkeSgpOyB0Zy5leHBhbmQoKTsgfQpjb25zdCB0Z1VzZXIgPSAodGcgJiYgdGcuaW5pdERhdGFVbnNhZmUgJiYgdGcuaW5pdERhdGFVbnNhZmUudXNlcikgfHwgbnVsbDsKY29uc3QgbWUgPSB7CiAgdWlkOiB0Z1VzZXIgPyB0Z1VzZXIuaWQgOiAxMDAwMDEsICAgICAgICAgICAgICAgICAgICAgICAvLyBkZW1vIGZhbGxiYWNrCiAgbmFtZTogdGdVc2VyID8gKHRnVXNlci5maXJzdF9uYW1lIHx8ICIiKSA6ICJEZW1vIFVzZXIiLAogIHVzZXJuYW1lOiB0Z1VzZXIgPyAodGdVc2VyLnVzZXJuYW1lIHx8ICIiKSA6ICJkZW1vX3VzZXIiCn07CmZ1bmN0aW9uIHJlZmVycmVySWQoKXsKICBjb25zdCBzcCA9ICh0ZyAmJiB0Zy5pbml0RGF0YVVuc2FmZSAmJiB0Zy5pbml0RGF0YVVuc2FmZS5zdGFydF9wYXJhbSkgfHwgIiI7CiAgY29uc3QgcSA9IG5ldyBVUkxTZWFyY2hQYXJhbXMobG9jYXRpb24uc2VhcmNoKS5nZXQoInN0YXJ0YXBwIikgfHwgIiI7CiAgY29uc3QgbSA9IChzcCB8fCBxKS5tYXRjaCgvXnJlZl8oXGQrKSQvKTsKICByZXR1cm4gbSA/IHBhcnNlSW50KG1bMV0pIDogbnVsbDsKfQpsZXQgc3RhdGUgPSBudWxsLCBtZXRob2QgPSAiYmthc2giOwoKZnVuY3Rpb24gdG9hc3QobXNnKXsKICBjb25zdCB0ID0gZG9jdW1lbnQuZ2V0RWxlbWVudEJ5SWQoInRvYXN0Iik7CiAgdC50ZXh0Q29udGVudCA9IG1zZzsgdC5jbGFzc0xpc3QuYWRkKCJzaG93Iik7CiAgc2V0VGltZW91dCgoKT0+dC5jbGFzc0xpc3QucmVtb3ZlKCJzaG93IiksIDM0MDApOwp9CmFzeW5jIGZ1bmN0aW9uIGFwaShwYXRoLCBib2R5KXsKICBjb25zdCBvcHQgPSBib2R5ID8ge21ldGhvZDoiUE9TVCIsIGhlYWRlcnM6eyJDb250ZW50LVR5cGUiOiJhcHBsaWNhdGlvbi9qc29uIn0sCiAgICAgICAgICAgICAgICAgICAgICBib2R5OiBKU09OLnN0cmluZ2lmeShPYmplY3QuYXNzaWduKHt1aWQ6bWUudWlkLCBuYW1lOm1lLm5hbWUsCiAgICAgICAgICAgICAgICAgICAgICAgIHVzZXJuYW1lOm1lLnVzZXJuYW1lLCBpbml0RGF0YTogdGcgPyB0Zy5pbml0RGF0YSA6ICIifSwgYm9keSkpfQogICAgICAgICAgICAgICAgICAgOiB7fTsKICBjb25zdCByID0gYXdhaXQgZmV0Y2gocGF0aCwgb3B0KTsKICByZXR1cm4gci5qc29uKCk7Cn0KZnVuY3Rpb24gZ28ocGFnZSl7CiAgZG9jdW1lbnQucXVlcnlTZWxlY3RvckFsbCgiLnBhZ2UiKS5mb3JFYWNoKHA9PnAuY2xhc3NMaXN0LnJlbW92ZSgiYWN0aXZlIikpOwogIGRvY3VtZW50LmdldEVsZW1lbnRCeUlkKCJwYWdlLSIrcGFnZSkuY2xhc3NMaXN0LmFkZCgiYWN0aXZlIik7CiAgZG9jdW1lbnQucXVlcnlTZWxlY3RvckFsbCgiLnRhYiIpLmZvckVhY2godD0+dC5jbGFzc0xpc3QudG9nZ2xlKCJhY3RpdmUiLCB0LmRhdGFzZXQucD09PXBhZ2UpKTsKICB3aW5kb3cuc2Nyb2xsVG8oMCwwKTsKfQpjb25zdCBmbXQgPSBuID0+ICLgp7MgIiArIE51bWJlcihuKS50b0ZpeGVkKDIpOwoKZnVuY3Rpb24gcmVuZGVyKCl7CiAgaWYgKCFzdGF0ZSkgcmV0dXJuOwogIGNvbnN0IHMgPSBzdGF0ZTsKICBkb2N1bWVudC5nZXRFbGVtZW50QnlJZCgidG9wTmFtZSIpLnRleHRDb250ZW50ID0gbWUudXNlcm5hbWUgPyAiQCIrbWUudXNlcm5hbWUgOiBtZS5uYW1lOwogIGRvY3VtZW50LmdldEVsZW1lbnRCeUlkKCJ0b3BBdmF0YXIiKS50ZXh0Q29udGVudCA9IChtZS5uYW1lfHwiUiIpWzBdLnRvVXBwZXJDYXNlKCk7CiAgZG9jdW1lbnQuZ2V0RWxlbWVudEJ5SWQoInRvcEJhbGFuY2UiKS50ZXh0Q29udGVudCA9IGZtdChzLmJhbGFuY2UpICsgIiAoJCIrcy51c2QudG9GaXhlZCg0KSsiKSI7CiAgZG9jdW1lbnQuZ2V0RWxlbWVudEJ5SWQoImhvbWVCYWxhbmNlIikudGV4dENvbnRlbnQgPSBmbXQocy5iYWxhbmNlKTsKICBkb2N1bWVudC5nZXRFbGVtZW50QnlJZCgiaG9tZVVzZCIpLnRleHRDb250ZW50ID0gIlVTRCAoJCIrcy51c2QudG9GaXhlZCg0KSsiKSI7CiAgZG9jdW1lbnQuZ2V0RWxlbWVudEJ5SWQoImhvbWVSZWYiKS50ZXh0Q29udGVudCA9IHMucmVmZXJyYWxzOwogIGRvY3VtZW50LmdldEVsZW1lbnRCeUlkKCJob21lQWRzIikudGV4dENvbnRlbnQgPQogICAgT2JqZWN0LnZhbHVlcyhzLmFkc190b2RheSkucmVkdWNlKChhLGIpPT5hK2IsMCk7CiAgZG9jdW1lbnQuZ2V0RWxlbWVudEJ5SWQoInJlZkJhciIpLnN0eWxlLndpZHRoID0KICAgIE1hdGgubWluKDEwMCwgcy5yZWZlcnJhbHMvcy5taW5fcmVmZXJyYWxzKjEwMCkgKyAiJSI7CiAgZG9jdW1lbnQuZ2V0RWxlbWVudEJ5SWQoInJlZlByb2dyZXNzIikudGV4dENvbnRlbnQgPQogICAgcy5yZWZlcnJhbHMgKyAiIC8gIiArIHMubWluX3JlZmVycmFscyArICIg4Kaw4KeH4Kar4Ka+4KawIjsKICBkb2N1bWVudC5nZXRFbGVtZW50QnlJZCgid2FsQmFsYW5jZSIpLnRleHRDb250ZW50ID0gZm10KHMuYmFsYW5jZSk7CiAgZG9jdW1lbnQuZ2V0RWxlbWVudEJ5SWQoIndhbFJlZiIpLnRleHRDb250ZW50ID0gcy5yZWZlcnJhbHMgKyAiIC8gIiArIHMubWluX3JlZmVycmFsczsKICBkb2N1bWVudC5nZXRFbGVtZW50QnlJZCgicHJvZkF2YXRhciIpLnRleHRDb250ZW50ID0gKG1lLm5hbWV8fCJSIilbMF0udG9VcHBlckNhc2UoKTsKICBkb2N1bWVudC5nZXRFbGVtZW50QnlJZCgicHJvZk5hbWUiKS50ZXh0Q29udGVudCA9IG1lLm5hbWUgfHwgIuCmrOCnjeCmr+CmrOCmueCmvuCmsOCmleCmvuCmsOCngCI7CiAgZG9jdW1lbnQuZ2V0RWxlbWVudEJ5SWQoInByb2ZVc2VyIikudGV4dENvbnRlbnQgPSBtZS51c2VybmFtZSA/ICJAIittZS51c2VybmFtZSA6ICIiOwogIGRvY3VtZW50LmdldEVsZW1lbnRCeUlkKCJwcm9mSWQiKS50ZXh0Q29udGVudCA9ICLgpobgpofgpqHgpr86ICIgKyBtZS51aWQ7CiAgZG9jdW1lbnQuZ2V0RWxlbWVudEJ5SWQoInN0QmFsIikudGV4dENvbnRlbnQgPSBmbXQocy5iYWxhbmNlKTsKICBkb2N1bWVudC5nZXRFbGVtZW50QnlJZCgic3RVc2QiKS50ZXh0Q29udGVudCA9ICIkIitzLnVzZC50b0ZpeGVkKDQpOwogIGRvY3VtZW50LmdldEVsZW1lbnRCeUlkKCJzdFJlZiIpLnRleHRDb250ZW50ID0gcy5yZWZlcnJhbHM7CiAgZG9jdW1lbnQuZ2V0RWxlbWVudEJ5SWQoInN0VGFzayIpLnRleHRDb250ZW50ID0gcy50YXNrc19kb25lOwogIGRvY3VtZW50LmdldEVsZW1lbnRCeUlkKCJzdFdkIikudGV4dENvbnRlbnQgPSBmbXQocy50b3RhbF93aXRoZHJhdyk7CiAgZG9jdW1lbnQuZ2V0RWxlbWVudEJ5SWQoInN0QWRzIikudGV4dENvbnRlbnQgPSBzLnRvdGFsX2FkczsKICByZW5kZXJBZHMoKTsKfQpmdW5jdGlvbiByZW5kZXJBZHMoKXsKICBjb25zdCBib3ggPSBkb2N1bWVudC5nZXRFbGVtZW50QnlJZCgiYWRMaXN0Iik7CiAgYm94LmlubmVySFRNTCA9IEFEX05FVFdPUktTLm1hcChuPT57CiAgICBjb25zdCBzZWVuID0gc3RhdGUuYWRzX3RvZGF5W24uaWRdIHx8IDAsIGxpbSA9IHN0YXRlLmFkX2xpbWl0c1tuLmlkXTsKICAgIGNvbnN0IGRvbmUgPSBzZWVuID49IGxpbTsKICAgIHJldHVybiBgPGRpdiBjbGFzcz0iY2FyZCBhZGNhcmQiPgogICAgICA8ZGl2IGNsYXNzPSJoZWFkIj48ZGl2IGNsYXNzPSJhZGxvZ28iPiR7bi5pY29ufTwvZGl2PgogICAgICAgIDxkaXYgY2xhc3M9Imdyb3ciPjxoMz4ke24ubmFtZX08L2gzPgogICAgICAgIDxkaXYgY2xhc3M9Im11dGVkIj7gpqrgp43gprDgpqTgpr8g4Kat4Ka/4KaJIDxzcGFuIGNsYXNzPSJncmVlbiI+4KezJHtzdGF0ZS5hZF9yZXdhcmQudG9GaXhlZCgyKX08L3NwYW4+PC9kaXY+PC9kaXY+CiAgICAgICAgPGI+JHtzZWVufS8ke2xpbX08L2I+PC9kaXY+CiAgICAgIDxkaXYgY2xhc3M9ImJhciI+PGkgc3R5bGU9IndpZHRoOiR7bGltP3NlZW4vbGltKjEwMDowfSUiPjwvaT48L2Rpdj4KICAgICAgPGJ1dHRvbiBjbGFzcz0iYnRuIGJ0bi1ncmVlbiIgJHtkb25lPyJkaXNhYmxlZCI6IiJ9IG9uY2xpY2s9IndhdGNoQWQoJyR7bi5pZH0nKSI+CiAgICAgICAgJHtkb25lID8gIuCmhuCmnOCmleCnh+CmsCDgprLgpr/gpq7gpr/gpp8g4Ka24KeH4Ka3IiA6ICLilrbvuI8g4KaF4KeN4Kav4Ka+4KahIOCmpuCnh+CmluCngeCmqCJ9PC9idXR0b24+PC9kaXY+YDsKICB9KS5qb2luKCIiKTsKfQphc3luYyBmdW5jdGlvbiBsb2FkVGFza3MoKXsKICBjb25zdCByID0gYXdhaXQgYXBpKCIvYXBpL3Rhc2tzIik7CiAgY29uc3QgYm94ID0gZG9jdW1lbnQuZ2V0RWxlbWVudEJ5SWQoInRhc2tMaXN0Iik7CiAgaWYgKCFyLm9rIHx8ICFyLnRhc2tzLmxlbmd0aCl7IGJveC5pbm5lckhUTUwgPSAnPHAgY2xhc3M9Im11dGVkIj7gpo/gppbgpqgg4KaV4KeL4Kao4KeLIOCmleCmvuCmnCDgpqjgp4fgpofgpaQg4Kaq4Kaw4KeHIOCmhuCmrOCmvuCmsCDgpqbgp4fgppbgp4HgpqjgpaQ8L3A+JzsgcmV0dXJuOyB9CiAgYm94LmlubmVySFRNTCA9IHIudGFza3MubWFwKHQ9PmA8ZGl2IGNsYXNzPSJjYXJkIHRhc2tjYXJkIj4KICAgIDxoMz4ke3QudGl0bGV9IDxzcGFuIGNsYXNzPSJncmVlbiI+4oCUIOCnsyR7TnVtYmVyKHQucmV3YXJkKS50b0ZpeGVkKDIpfTwvc3Bhbj48L2gzPgogICAgPHAgY2xhc3M9Im11dGVkIj4ke3QuZGVzY3JpcHRpb258fCIifTwvcD4KICAgICR7dC5saW5rID8gYDxwIHN0eWxlPSJtYXJnaW46OHB4IDAiPjxhIGhyZWY9IiR7dC5saW5rfSIgdGFyZ2V0PSJfYmxhbmsiIHJlbD0ibm9vcGVuZXIiPiR7dC5saW5rfTwvYT48L3A+YCA6ICIifQogICAgPHRleHRhcmVhIGlkPSJwcm9vZi0ke3QuaWR9IiByb3dzPSIyIiBwbGFjZWhvbGRlcj0i4Kaq4KeN4Kaw4KeB4KarIOCmsuCmv+CmluCngeCmqCAo4Ka44KeN4KaV4KeN4Kaw4Ka/4Kao4Ka24Kaf4KeH4KawIOCmrOCmv+CmrOCmsOCmoyAvIOCmh+CmieCmnOCmvuCmsOCmqOCnh+CmrikiPjwvdGV4dGFyZWE+CiAgICA8YnV0dG9uIGNsYXNzPSJidG4gYnRuLWdyZWVuIiBvbmNsaWNrPSJzdWJtaXRQcm9vZigke3QuaWR9KSI+4Kaq4KeN4Kaw4KeB4KarIOCmnOCmruCmviDgpqbgpr/gpqg8L2J1dHRvbj48L2Rpdj5gKS5qb2luKCIiKTsKfQphc3luYyBmdW5jdGlvbiBzdWJtaXRQcm9vZih0YXNrSWQpewogIGNvbnN0IHByb29mID0gZG9jdW1lbnQuZ2V0RWxlbWVudEJ5SWQoInByb29mLSIrdGFza0lkKS52YWx1ZS50cmltKCk7CiAgaWYgKCFwcm9vZikgcmV0dXJuIHRvYXN0KCLgpobgppfgp4cg4Kaq4KeN4Kaw4KeB4KarIOCmsuCmv+CmluCngeCmqCIpOwogIGNvbnN0IHIgPSBhd2FpdCBhcGkoIi9hcGkvcHJvb2YiLCB7dGFza19pZDp0YXNrSWQsIHByb29mfSk7CiAgdG9hc3Qoci5vayA/IHIubWVzc2FnZSA6IHIuZXJyb3IpOwogIGlmIChyLm9rKSBkb2N1bWVudC5nZXRFbGVtZW50QnlJZCgicHJvb2YtIit0YXNrSWQpLnZhbHVlID0gIiI7Cn0KZnVuY3Rpb24gd2F0Y2hBZChuZXR3b3JrKXsKICBjb25zdCBjZmcgPSBBRF9DT05GSUdbbmV0d29ya107CiAgY29uc3QgbW9kYWwgPSBkb2N1bWVudC5nZXRFbGVtZW50QnlJZCgiYWRNb2RhbCIpOwogIGRvY3VtZW50LmdldEVsZW1lbnRCeUlkKCJhZE1vZGFsVGl0bGUiKS50ZXh0Q29udGVudCA9CiAgICBuZXR3b3JrWzBdLnRvVXBwZXJDYXNlKCkrbmV0d29yay5zbGljZSgxKSArICIg4KaF4KeN4Kav4Ka+4KahIOCmmuCmsuCmm+Cnhy4uLiI7CiAgZG9jdW1lbnQuZ2V0RWxlbWVudEJ5SWQoImFkTW9kYWxUZXh0IikudGV4dENvbnRlbnQgPSBjZmcuem9uZUlkCiAgICA/ICLgpoXgp43gpq/gpr7gpqHgpp/gpr8g4Ka44Kau4KeN4Kaq4KeC4Kaw4KeN4KajIOCmpuCnh+CmluCngeCmqCIgOiAi4Kah4KeH4Kau4KeLIOCmruCni+CmoSDigJQg4KaF4KeN4Kav4Ka+4KahIOCmqOCnh+Cmn+Cmk+Cmr+CmvOCmvuCmsOCnjeCmleCnh+CmsCB6b25lIElEIOCmrOCmuOCmvuCmsuCnhyDgpobgprjgprIg4KaF4KeN4Kav4Ka+4KahIOCmpuCnh+CmluCmvuCmrOCnhyI7CiAgbW9kYWwuY2xhc3NMaXN0LmFkZCgic2hvdyIpOwogIGxldCBsZWZ0ID0gNTsKICBjb25zdCBjID0gZG9jdW1lbnQuZ2V0RWxlbWVudEJ5SWQoImFkQ291bnQiKTsKICBjLnRleHRDb250ZW50ID0gbGVmdDsKICBjb25zdCBpdiA9IHNldEludGVydmFsKGFzeW5jICgpPT57CiAgICBsZWZ0LS07IGMudGV4dENvbnRlbnQgPSBNYXRoLm1heChsZWZ0LDApOwogICAgaWYgKGxlZnQgPD0gMCl7CiAgICAgIGNsZWFySW50ZXJ2YWwoaXYpOyBtb2RhbC5jbGFzc0xpc3QucmVtb3ZlKCJzaG93Iik7CiAgICAgIGNvbnN0IHIgPSBhd2FpdCBhcGkoIi9hcGkvYWQtdmlldyIsIHtuZXR3b3JrfSk7CiAgICAgIGlmIChyLm9rKXsgc3RhdGUgPSByLm1lOyByZW5kZXIoKTsgdG9hc3Qoci5tZXNzYWdlKTsgfQogICAgICBlbHNlIHRvYXN0KHIuZXJyb3IpOwogICAgfQogIH0sIDEwMDApOwp9CmZ1bmN0aW9uIHBpY2tNZXRob2QoZWwpewogIGRvY3VtZW50LnF1ZXJ5U2VsZWN0b3JBbGwoIi5tZXRob2QiKS5mb3JFYWNoKG09Pm0uY2xhc3NMaXN0LnJlbW92ZSgic2VsIikpOwogIGVsLmNsYXNzTGlzdC5hZGQoInNlbCIpOyBtZXRob2QgPSBlbC5kYXRhc2V0Lm07CiAgZG9jdW1lbnQuZ2V0RWxlbWVudEJ5SWQoImFjY0xhYmVsIikudGV4dENvbnRlbnQgPQogICAgbWV0aG9kPT09ImJpbmFuY2UiID8gIkJpbmFuY2UgVVNEVCDgpoXgp43gpq/gpr7gpqHgp43gprDgp4fgprggKEJFUDIwKSIgOiAobWV0aG9kPT09ImJrYXNoIiA/ICJiS2FzaCDgpqjgpq7gp43gpqzgprAiIDogIk5hZ2FkIOCmqOCmruCnjeCmrOCmsCIpOwogIGRvY3VtZW50LmdldEVsZW1lbnRCeUlkKCJhY2NJbnB1dCIpLnBsYWNlaG9sZGVyID0gbWV0aG9kPT09ImJpbmFuY2UiID8gIjB4Li4uIiA6ICIwMVhYWFhYWFhYWCI7Cn0KZnVuY3Rpb24gc2V0QW10KG4peyBkb2N1bWVudC5nZXRFbGVtZW50QnlJZCgiYW10SW5wdXQiKS52YWx1ZSA9IG47IH0KYXN5bmMgZnVuY3Rpb24gd2l0aGRyYXcoKXsKICBjb25zdCBhY2NvdW50ID0gZG9jdW1lbnQuZ2V0RWxlbWVudEJ5SWQoImFjY0lucHV0IikudmFsdWUudHJpbSgpOwogIGNvbnN0IGFtb3VudCA9IHBhcnNlRmxvYXQoZG9jdW1lbnQuZ2V0RWxlbWVudEJ5SWQoImFtdElucHV0IikudmFsdWUgfHwgMCk7CiAgaWYgKCFhY2NvdW50KSByZXR1cm4gdG9hc3QoIuCmqOCmruCnjeCmrOCmsC/gpoXgp43gpq/gpr7gpqHgp43gprDgp4fgprgg4Kam4Ka/4KaoIik7CiAgaWYgKCFhbW91bnQpIHJldHVybiB0b2FzdCgi4Kaq4Kaw4Ka/4Kau4Ka+4KajIOCmsuCmv+CmluCngeCmqCIpOwogIGNvbnN0IHIgPSBhd2FpdCBhcGkoIi9hcGkvd2l0aGRyYXciLCB7bWV0aG9kLCBhY2NvdW50LCBhbW91bnR9KTsKICBpZiAoci5vayl7IHN0YXRlID0gci5tZTsgcmVuZGVyKCk7IH0KICB0b2FzdChyLm9rID8gci5tZXNzYWdlIDogci5lcnJvcik7Cn0KZnVuY3Rpb24gY29weVJlZigpewogIGNvbnN0IGxpbmsgPSAiaHR0cHM6Ly90Lm1lLyIgKyBCT1RfVVNFUk5BTUUgKyAiP3N0YXJ0YXBwPXJlZl8iICsgbWUudWlkOwogIGlmIChuYXZpZ2F0b3IuY2xpcGJvYXJkKSBuYXZpZ2F0b3IuY2xpcGJvYXJkLndyaXRlVGV4dChsaW5rKTsKICB0b2FzdCgi4Kaw4KeH4Kar4Ka+4KawIOCmsuCmv+CmguCmlSDgppXgpqrgpr8g4Ka54Kav4Ka84KeH4Kab4KeHOiAiICsgbGluayk7Cn0KKGFzeW5jIGZ1bmN0aW9uIGluaXQoKXsKICBjb25zdCByID0gYXdhaXQgYXBpKCIvYXBpL3JlZ2lzdGVyIiwge3JlZmVycmVyOiByZWZlcnJlcklkKCl9KTsKICBpZiAoci5vayl7IHN0YXRlID0gci5tZTsgcmVuZGVyKCk7IH0KICBsb2FkVGFza3MoKTsKfSkoKTsKPC9zY3JpcHQ+CjwvYm9keT4KPC9odG1sPgo="
DB_PATH = os.path.join(BASE, "miniapp.db")
BOT_TOKEN = os.environ.get("BOT_TOKEN", "")  # only needed for initData validation

MIN_WITHDRAW = 300
MIN_REFERRALS = 10
REFERRAL_BONUS = 20
AD_REWARD = 1.0
AD_LIMITS = {"monetag": 50, "gigapub": 30, "adsgram": 20, "adsterra": 10}
USD_RATE = 120.0  # approx taka per USD, display only


def db():
    c = sqlite3.connect(DB_PATH)
    c.row_factory = sqlite3.Row
    return c


def init_db():
    c = db()
    c.executescript("""
    CREATE TABLE IF NOT EXISTS users(
        id INTEGER PRIMARY KEY, name TEXT, username TEXT,
        balance REAL DEFAULT 0, referrer INTEGER, joined INTEGER);
    CREATE TABLE IF NOT EXISTS tasks(
        id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT, description TEXT,
        reward REAL, link TEXT, active INTEGER DEFAULT 1);
    CREATE TABLE IF NOT EXISTS submissions(
        id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, task_id INTEGER,
        proof TEXT, status TEXT DEFAULT 'pending', created INTEGER);
    CREATE TABLE IF NOT EXISTS withdraws(
        id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, amount REAL,
        method TEXT, account TEXT, status TEXT DEFAULT 'pending', created INTEGER);
    CREATE TABLE IF NOT EXISTS ad_views(
        id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, network TEXT,
        day TEXT, created INTEGER);
    """)
    if not c.execute("SELECT COUNT(*) FROM tasks").fetchone()[0]:
        c.execute("INSERT INTO tasks(title,description,reward,link) VALUES(?,?,?,?)",
                  ("Blog visit koro",
                   "Link-e giye blog-ta visit koro, 1 minute thako, tarpor screenshot-er proof dao",
                   5, "https://dcprompt24.blogspot.com"))
    c.commit()
    c.close()


def validate_init_data(init_data: str) -> bool:
    """TODO: enable before public launch.

    Telegram signs initData with the bot token. Verify:
      secret = HMAC_SHA256(key=b"WebAppData", msg=bot_token)
      check hash == HMAC_SHA256(key=secret, msg=data_check_string)
    Until BOT_TOKEN is configured this returns True (demo/dev mode only).
    """
    if not BOT_TOKEN:
        return True
    try:
        pairs = dict(parse_qsl(init_data, keep_blank_values=True))
        got = pairs.pop("hash", "")
        check = "\n".join(f"{k}={v}" for k, v in sorted(pairs.items()))
        secret = hmac.new(b"WebAppData", BOT_TOKEN.encode(), hashlib.sha256).digest()
        calc = hmac.new(secret, check.encode(), hashlib.sha256).hexdigest()
        return hmac.compare_digest(calc, got)
    except Exception:
        return False


def get_or_create_user(c, uid, name="", username="", referrer=None):
    row = c.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
    if row:
        return row, False
    ref = None
    if referrer and int(referrer) != int(uid):
        if c.execute("SELECT id FROM users WHERE id=?", (int(referrer),)).fetchone():
            ref = int(referrer)
    c.execute("INSERT INTO users(id,name,username,balance,referrer,joined) VALUES(?,?,?,?,?,?)",
              (uid, name, username, 0, ref, int(time.time())))
    if ref:  # referral bonus, once, at first registration
        c.execute("UPDATE users SET balance=balance+? WHERE id=?", (REFERRAL_BONUS, ref))
    c.commit()
    return c.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone(), True


def me_payload(c, uid):
    u = c.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
    today = date.today().isoformat()
    ads_today = {n: 0 for n in AD_LIMITS}
    for r in c.execute("SELECT network, COUNT(*) n FROM ad_views WHERE user_id=? AND day=? GROUP BY network",
                       (uid, today)):
        ads_today[r["network"]] = r["n"]
    return {
        "id": u["id"], "name": u["name"] or "", "username": u["username"] or "",
        "balance": round(u["balance"], 2),
        "usd": round(u["balance"] / USD_RATE, 4),
        "referrals": c.execute("SELECT COUNT(*) FROM users WHERE referrer=?", (uid,)).fetchone()[0],
        "tasks_done": c.execute(
            "SELECT COUNT(*) FROM submissions WHERE user_id=? AND status='approved'", (uid,)).fetchone()[0],
        "total_withdraw": round(c.execute(
            "SELECT COALESCE(SUM(amount),0) FROM withdraws WHERE user_id=? AND status='paid'",
            (uid,)).fetchone()[0], 2),
        "total_ads": c.execute("SELECT COUNT(*) FROM ad_views WHERE user_id=?", (uid,)).fetchone()[0],
        "ads_today": ads_today, "ad_limits": AD_LIMITS, "ad_reward": AD_REWARD,
        "min_withdraw": MIN_WITHDRAW, "min_referrals": MIN_REFERRALS,
        "referral_bonus": REFERRAL_BONUS,
    }


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def send_json(self, obj, code=200):
        body = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def read_json(self):
        n = int(self.headers.get("Content-Length") or 0)
        try:
            return json.loads(self.rfile.read(n) or b"{}")
        except Exception:
            return {}

    def do_GET(self):
        u = urlparse(self.path)
        q = parse_qs(u.query)
        if u.path in ("/", "/index.html"):
            try:
                with open(os.path.join(BASE, "index.html"), "rb") as f:
                    body = f.read()
            except FileNotFoundError:
                body = base64.b64decode(INDEX_HTML_B64)
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        elif u.path == "/api/me":
            uid = int((q.get("uid") or [0])[0] or 0)
            if not uid:
                return self.send_json({"ok": False, "error": "uid lagbe"}, 400)
            c = db()
            get_or_create_user(c, uid)
            payload = me_payload(c, uid)
            c.close()
            self.send_json({"ok": True, "me": payload})
        elif u.path == "/api/tasks":
            c = db()
            rows = [dict(r) for r in c.execute(
                "SELECT id,title,description,reward,link FROM tasks WHERE active=1 ORDER BY id")]
            c.close()
            self.send_json({"ok": True, "tasks": rows})
        else:
            self.send_json({"ok": False, "error": "not found"}, 404)

    def do_POST(self):
        u = urlparse(self.path)
        data = self.read_json()
        if not validate_init_data(data.get("initData", "")):
            return self.send_json({"ok": False, "error": "initData validation fail"}, 403)
        uid = int(data.get("uid") or 0)
        if not uid:
            return self.send_json({"ok": False, "error": "uid lagbe"}, 400)
        c = db()
        get_or_create_user(c, uid, data.get("name", ""), data.get("username", ""),
                           data.get("referrer"))

        if u.path == "/api/register":
            self.send_json({"ok": True, "me": me_payload(c, uid)})

        elif u.path == "/api/proof":
            task_id = int(data.get("task_id") or 0)
            proof = (data.get("proof") or "").strip()
            if not task_id or not proof:
                return self.send_json({"ok": False, "error": "কাজ আর প্রুফ দুটোই লাগবে"}, 400)
            dup = c.execute("SELECT id FROM submissions WHERE user_id=? AND task_id=? AND status IN ('pending','approved')",
                            (uid, task_id)).fetchone()
            if dup:
                return self.send_json({"ok": False, "error": "এই কাজের প্রুফ আগেই জমা দেওয়া হয়েছে"}, 400)
            c.execute("INSERT INTO submissions(user_id,task_id,proof,created) VALUES(?,?,?,?)",
                      (uid, task_id, proof, int(time.time())))
            c.commit()
            self.send_json({"ok": True, "message": "প্রুফ জমা হয়েছে! অ্যাডমিন চেক করে ব্যালেন্সে টাকা যোগ করবে।"})

        elif u.path == "/api/ad-view":
            network = (data.get("network") or "").lower()
            if network not in AD_LIMITS:
                return self.send_json({"ok": False, "error": "ভুল অ্যাড নেটওয়ার্ক"}, 400)
            today = date.today().isoformat()
            seen = c.execute("SELECT COUNT(*) FROM ad_views WHERE user_id=? AND network=? AND day=?",
                             (uid, network, today)).fetchone()[0]
            if seen >= AD_LIMITS[network]:
                return self.send_json({"ok": False,
                                       "error": f"আজকের {network} অ্যাড লিমিট শেষ ({AD_LIMITS[network]}/{AD_LIMITS[network]})"}, 400)
            c.execute("INSERT INTO ad_views(user_id,network,day,created) VALUES(?,?,?,?)",
                      (uid, network, today, int(time.time())))
            c.execute("UPDATE users SET balance=balance+? WHERE id=?", (AD_REWARD, uid))
            c.commit()
            self.send_json({"ok": True, "message": f"৳{AD_REWARD:.2f} ব্যালেন্সে যোগ হয়েছে!",
                            "me": me_payload(c, uid)})

        elif u.path == "/api/withdraw":
            amount = float(data.get("amount") or 0)
            method = (data.get("method") or "").strip()
            account = (data.get("account") or "").strip()
            me = me_payload(c, uid)
            if method not in ("bkash", "nagad", "binance") or not account:
                return self.send_json({"ok": False, "error": "পেমেন্ট মেথড আর নম্বর/অ্যাড্রেস দিন"}, 400)
            if amount < MIN_WITHDRAW:
                return self.send_json({"ok": False,
                                       "error": f"সর্বনিম্ন উইথড্র ৳{MIN_WITHDRAW}। আপনার ব্যালেন্স ৳{me['balance']:.2f}"}, 400)
            if me["referrals"] < MIN_REFERRALS:
                return self.send_json({"ok": False,
                                       "error": f"উইথড্র করতে কমপক্ষে {MIN_REFERRALS} জন রেফার লাগবে। আপনার রেফার: {me['referrals']} জন"}, 400)
            if amount > me["balance"]:
                return self.send_json({"ok": False,
                                       "error": f"ব্যালেন্সে এত টাকা নেই। আপনার ব্যালেন্স ৳{me['balance']:.2f}"}, 400)
            c.execute("UPDATE users SET balance=balance-? WHERE id=?", (amount, uid))
            c.execute("INSERT INTO withdraws(user_id,amount,method,account,created) VALUES(?,?,?,?,?)",
                      (uid, amount, method, account, int(time.time())))
            c.commit()
            self.send_json({"ok": True,
                            "message": "উইথড্র রিকোয়েস্ট জমা হয়েছে! অ্যাডমিন পেমেন্ট করে জানাবে।",
                            "me": me_payload(c, uid)})
        else:
            self.send_json({"ok": False, "error": "not found"}, 404)
        c.close()


if __name__ == "__main__":
    init_db()
    port = int(sys.argv[1]) if len(sys.argv) > 1 else int(os.environ.get("PORT", 8080))
    print(f"Mini app server cholche: http://0.0.0.0:{port}")
    ThreadingHTTPServer(("0.0.0.0", port), Handler).serve_forever()

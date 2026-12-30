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
INDEX_HTML_B64 = "PCFET0NUWVBFIGh0bWw+CjxodG1sIGxhbmc9ImJuIj4KPGhlYWQ+CjxtZXRhIGNoYXJzZXQ9IlVURi04Ij4KPG1ldGEgbmFtZT0idmlld3BvcnQiIGNvbnRlbnQ9IndpZHRoPWRldmljZS13aWR0aCwgaW5pdGlhbC1zY2FsZT0xLCBtYXhpbXVtLXNjYWxlPTEsIHVzZXItc2NhbGFibGU9bm8iPgo8dGl0bGU+QWRzIENsaWNrPC90aXRsZT4KPHNjcmlwdCBzcmM9Imh0dHBzOi8vdGVsZWdyYW0ub3JnL2pzL3RlbGVncmFtLXdlYi1hcHAuanMiPjwvc2NyaXB0Pgo8c2NyaXB0IHNyYz0iLy9saWJ0bC5jb20vc2RrLmpzIiBkYXRhLXpvbmU9IjEyNjAxMTMyIiBkYXRhLXNkaz0ic2hvd18xMjYwMTEzMiI+PC9zY3JpcHQ+CjxzdHlsZT4KICAqe2JveC1zaXppbmc6Ym9yZGVyLWJveDttYXJnaW46MDtwYWRkaW5nOjA7LXdlYmtpdC10YXAtaGlnaGxpZ2h0LWNvbG9yOnRyYW5zcGFyZW50fQogIGJvZHl7Zm9udC1mYW1pbHk6c3lzdGVtLXVpLC1hcHBsZS1zeXN0ZW0sIlNlZ29lIFVJIixSb2JvdG8sIk5vdG8gU2FucyBCZW5nYWxpIixzYW5zLXNlcmlmOwogICAgICAgYmFja2dyb3VuZDojZjJmN2YyO2NvbG9yOiMxNzMwMWI7cGFkZGluZy1ib3R0b206OTJweH0KICAudG9wYmFye3Bvc2l0aW9uOnN0aWNreTt0b3A6MDt6LWluZGV4OjEwO2JhY2tncm91bmQ6I2ZmZjtkaXNwbGF5OmZsZXg7YWxpZ24taXRlbXM6Y2VudGVyOwogICAgICAgICAgZ2FwOjEwcHg7cGFkZGluZzoxMHB4IDE0cHg7Ym94LXNoYWRvdzowIDFweCA2cHggcmdiYSgwLDAsMCwuMDYpfQogIC5hdmF0YXJ7d2lkdGg6NDJweDtoZWlnaHQ6NDJweDtib3JkZXItcmFkaXVzOjUwJTtiYWNrZ3JvdW5kOiMyZTdkMzI7Y29sb3I6I2ZmZjsKICAgICAgICAgIGRpc3BsYXk6ZmxleDthbGlnbi1pdGVtczpjZW50ZXI7anVzdGlmeS1jb250ZW50OmNlbnRlcjtmb250LXdlaWdodDo3MDA7Zm9udC1zaXplOjE4cHh9CiAgLnRvcGJhciAud2hve2ZsZXg6MTttaW4td2lkdGg6MH0KICAudG9wYmFyIC51bmFtZXtmb250LXdlaWdodDo3MDA7d2hpdGUtc3BhY2U6bm93cmFwO292ZXJmbG93OmhpZGRlbjt0ZXh0LW92ZXJmbG93OmVsbGlwc2lzfQogIC5waWxse2Rpc3BsYXk6aW5saW5lLWJsb2NrO2JhY2tncm91bmQ6I2U4ZjVlOTtjb2xvcjojMmU3ZDMyO2JvcmRlci1yYWRpdXM6OTk5cHg7CiAgICAgICAgcGFkZGluZzoycHggMTBweDtmb250LXdlaWdodDo3MDA7Zm9udC1zaXplOjEzcHg7bWFyZ2luLXRvcDoycHh9CiAgLnBhZ2V7ZGlzcGxheTpub25lO3BhZGRpbmc6MTRweH0KICAucGFnZS5hY3RpdmV7ZGlzcGxheTpibG9ja30KICAuY2FyZHtiYWNrZ3JvdW5kOiNmZmY7Ym9yZGVyLXJhZGl1czoxOHB4O3BhZGRpbmc6MTZweDttYXJnaW4tYm90dG9tOjE0cHg7CiAgICAgICAgYm94LXNoYWRvdzowIDJweCAxMHB4IHJnYmEoNDYsMTI1LDUwLC4wOCl9CiAgLmhlcm97YmFja2dyb3VuZDpsaW5lYXItZ3JhZGllbnQoMTM1ZGVnLCM0M2EwNDcsIzFiNWUyMCk7Y29sb3I6I2ZmZjtib3JkZXItcmFkaXVzOjIycHg7CiAgICAgICAgcGFkZGluZzoyMHB4O21hcmdpbi1ib3R0b206MTRweDtwb3NpdGlvbjpyZWxhdGl2ZTtvdmVyZmxvdzpoaWRkZW59CiAgLmhlcm8gLmxhYmVse29wYWNpdHk6Ljk7Zm9udC1zaXplOjE0cHh9CiAgLmhlcm8gLmFtb3VudHtmb250LXNpemU6NDJweDtmb250LXdlaWdodDo4MDA7bGluZS1oZWlnaHQ6MS4xNX0KICAuaGVybyAudXNke2Rpc3BsYXk6aW5saW5lLWJsb2NrO2JhY2tncm91bmQ6cmdiYSgwLDAsMCwuMjUpO2JvcmRlci1yYWRpdXM6OTk5cHg7CiAgICAgICAgICAgICBwYWRkaW5nOjNweCAxMnB4O2ZvbnQtc2l6ZToxM3B4O21hcmdpbjo2cHggMCAxNnB4fQogIC5oZXJvIC5iaXJke3Bvc2l0aW9uOmFic29sdXRlO3JpZ2h0OjE0cHg7dG9wOjE2cHg7Zm9udC1zaXplOjU0cHh9CiAgLmJ0bnJvd3tkaXNwbGF5OmZsZXg7Z2FwOjEwcHh9CiAgLmJ0bntmbGV4OjE7Ym9yZGVyOjA7Ym9yZGVyLXJhZGl1czoxNHB4O3BhZGRpbmc6MTRweDtmb250LXNpemU6MTZweDtmb250LXdlaWdodDo3MDA7Y3Vyc29yOnBvaW50ZXJ9CiAgLmJ0bi1saWdodHtiYWNrZ3JvdW5kOiNmZmY7Y29sb3I6IzE3MzAxYn0KICAuYnRuLWRhcmt7YmFja2dyb3VuZDojMTIzZDE3O2NvbG9yOiNmZmZ9CiAgLmJ0bi1ncmVlbntiYWNrZ3JvdW5kOiMyZTdkMzI7Y29sb3I6I2ZmZjt3aWR0aDoxMDAlfQogIC5idG46ZGlzYWJsZWR7b3BhY2l0eTouNDV9CiAgLmdyaWQye2Rpc3BsYXk6Z3JpZDtncmlkLXRlbXBsYXRlLWNvbHVtbnM6MWZyIDFmcjtnYXA6MTJweDttYXJnaW4tYm90dG9tOjE0cHh9CiAgLmdyaWQze2Rpc3BsYXk6Z3JpZDtncmlkLXRlbXBsYXRlLWNvbHVtbnM6MWZyIDFmciAxZnI7Z2FwOjEwcHg7bWFyZ2luLWJvdHRvbToxNHB4fQogIC5zdGF0e2JhY2tncm91bmQ6I2ZmZjtib3JkZXItcmFkaXVzOjE2cHg7cGFkZGluZzoxNHB4IDEwcHg7dGV4dC1hbGlnbjpjZW50ZXI7CiAgICAgICAgYm94LXNoYWRvdzowIDJweCAxMHB4IHJnYmEoNDYsMTI1LDUwLC4wOCk7Ym9yZGVyLXRvcDo0cHggc29saWQgIzY2YmI2YX0KICAuc3RhdCAuaWNve2ZvbnQtc2l6ZToyNnB4fQogIC5zdGF0IC5jYXB7Y29sb3I6IzViNzI2MDtmb250LXNpemU6MTNweDttYXJnaW46NHB4IDB9CiAgLnN0YXQgLnZhbHtjb2xvcjojMmU3ZDMyO2ZvbnQtd2VpZ2h0OjgwMDtmb250LXNpemU6MTlweH0KICAucm93Y2FyZHtkaXNwbGF5OmZsZXg7YWxpZ24taXRlbXM6Y2VudGVyO2dhcDoxMnB4fQogIC5yb3djYXJkIC5ncm93e2ZsZXg6MX0KICAucm93Y2FyZCBoM3tmb250LXNpemU6MTZweH0KICAubXV0ZWR7Y29sb3I6IzViNzI2MDtmb250LXNpemU6MTNweH0KICAuZ3JlZW57Y29sb3I6IzJlN2QzMjtmb250LXdlaWdodDo4MDB9CiAgLmFkY2FyZCAuaGVhZHtkaXNwbGF5OmZsZXg7YWxpZ24taXRlbXM6Y2VudGVyO2dhcDoxMnB4O21hcmdpbi1ib3R0b206MTBweH0KICAuYWRsb2dve3dpZHRoOjQ2cHg7aGVpZ2h0OjQ2cHg7Ym9yZGVyLXJhZGl1czoxMnB4O2JhY2tncm91bmQ6I2U4ZjVlOTtkaXNwbGF5OmZsZXg7CiAgICAgICAgICBhbGlnbi1pdGVtczpjZW50ZXI7anVzdGlmeS1jb250ZW50OmNlbnRlcjtmb250LXNpemU6MjRweH0KICAuYmFye2hlaWdodDoxMHB4O2JhY2tncm91bmQ6I2UwZThlMDtib3JkZXItcmFkaXVzOjk5OXB4O292ZXJmbG93OmhpZGRlbjttYXJnaW46OHB4IDAgMTJweH0KICAuYmFyPml7ZGlzcGxheTpibG9jaztoZWlnaHQ6MTAwJTtiYWNrZ3JvdW5kOmxpbmVhci1ncmFkaWVudCg5MGRlZywjNjZiYjZhLCMyZTdkMzIpO2JvcmRlci1yYWRpdXM6OTk5cHh9CiAgLnRhc2tjYXJkIGgze21hcmdpbi1ib3R0b206NHB4fQogIC50YXNrY2FyZCBhe2NvbG9yOiMyZTdkMzI7Zm9udC13ZWlnaHQ6NzAwO3dvcmQtYnJlYWs6YnJlYWstYWxsfQogIHRleHRhcmVhLGlucHV0LHNlbGVjdHt3aWR0aDoxMDAlO2JvcmRlcjoxLjVweCBzb2xpZCAjY2ZlM2QwO2JvcmRlci1yYWRpdXM6MTJweDtwYWRkaW5nOjEycHg7CiAgICAgICAgZm9udC1zaXplOjE1cHg7bWFyZ2luOjhweCAwIDEycHg7YmFja2dyb3VuZDojZmJmZWZiO2ZvbnQtZmFtaWx5OmluaGVyaXR9CiAgLm1ldGhvZHN7ZGlzcGxheTpncmlkO2dyaWQtdGVtcGxhdGUtY29sdW1uczoxZnIgMWZyIDFmcjtnYXA6MTBweDttYXJnaW46MTBweCAwIDE0cHh9CiAgLm1ldGhvZHtib3JkZXI6MnB4IHNvbGlkICNjZmUzZDA7Ym9yZGVyLXJhZGl1czoxNHB4O3BhZGRpbmc6MTRweCA2cHg7dGV4dC1hbGlnbjpjZW50ZXI7CiAgICAgICAgICBjdXJzb3I6cG9pbnRlcjtmb250LXdlaWdodDo3MDA7YmFja2dyb3VuZDojZmZmfQogIC5tZXRob2Quc2Vse2JvcmRlci1jb2xvcjojMmU3ZDMyO2JhY2tncm91bmQ6I2U4ZjVlOTtjb2xvcjojMmU3ZDMyfQogIC5wcmVzZXRze2Rpc3BsYXk6ZmxleDtnYXA6OHB4O2ZsZXgtd3JhcDp3cmFwO21hcmdpbi1ib3R0b206NnB4fQogIC5wcmVzZXR7Ym9yZGVyOjEuNXB4IHNvbGlkICNhNWQ2YTc7Y29sb3I6IzJlN2QzMjtiYWNrZ3JvdW5kOiNmZmY7Ym9yZGVyLXJhZGl1czo5OTlweDsKICAgICAgICAgIHBhZGRpbmc6N3B4IDE2cHg7Zm9udC13ZWlnaHQ6NzAwO2N1cnNvcjpwb2ludGVyfQogIC5jb25ke2Rpc3BsYXk6ZmxleDtqdXN0aWZ5LWNvbnRlbnQ6c3BhY2UtYmV0d2VlbjtwYWRkaW5nOjlweCAwO2JvcmRlci1ib3R0b206MXB4IGRhc2hlZCAjZGNlYmRkO2ZvbnQtc2l6ZToxNHB4fQogIC5wcm9maWxlLWhlYWR7dGV4dC1hbGlnbjpjZW50ZXI7YmFja2dyb3VuZDojZWVmN2VlO2JvcmRlcjoxcHggc29saWQgI2Q3ZWNkOH0KICAucHJvZmlsZS1oZWFkIC5hdmF0YXJ7d2lkdGg6ODRweDtoZWlnaHQ6ODRweDtmb250LXNpemU6MzRweDttYXJnaW46NnB4IGF1dG8gMTBweDtib3JkZXI6NHB4IHNvbGlkICM2NmJiNmF9CiAgLnJ1bGVzIGxpe21hcmdpbjowIDAgOXB4IDE4cHg7bGluZS1oZWlnaHQ6MS41NTtmb250LXNpemU6MTRweH0KICAudGFiYmFye3Bvc2l0aW9uOmZpeGVkO2xlZnQ6MDtyaWdodDowO2JvdHRvbTowO3otaW5kZXg6MjA7YmFja2dyb3VuZDojZmZmO2Rpc3BsYXk6ZmxleDsKICAgICAgICAgIGJveC1zaGFkb3c6MCAtMnB4IDEycHggcmdiYSgwLDAsMCwuMDgpO3BhZGRpbmc6NnB4IDRweCBjYWxjKDZweCArIGVudihzYWZlLWFyZWEtaW5zZXQtYm90dG9tKSl9CiAgLnRhYntmbGV4OjE7YmFja2dyb3VuZDpub25lO2JvcmRlcjowO2N1cnNvcjpwb2ludGVyO2NvbG9yOiM1YjcyNjA7Zm9udC1zaXplOjEycHg7Zm9udC13ZWlnaHQ6NjAwOwogICAgICAgZGlzcGxheTpmbGV4O2ZsZXgtZGlyZWN0aW9uOmNvbHVtbjthbGlnbi1pdGVtczpjZW50ZXI7Z2FwOjJweDtwYWRkaW5nOjRweCAwO2ZvbnQtZmFtaWx5OmluaGVyaXR9CiAgLnRhYiAuaWNve2ZvbnQtc2l6ZToyMnB4O2xpbmUtaGVpZ2h0OjF9CiAgLnRhYi5hY3RpdmV7Y29sb3I6IzJlN2QzMn0KICAudGFiLmNlbnRlciAuaWNve3dpZHRoOjU0cHg7aGVpZ2h0OjU0cHg7bWFyZ2luLXRvcDotMjZweDtib3JkZXItcmFkaXVzOjUwJTtjb2xvcjojZmZmO2ZvbnQtc2l6ZToyNnB4OwogICAgICAgYmFja2dyb3VuZDpsaW5lYXItZ3JhZGllbnQoMTM1ZGVnLCM2NmJiNmEsIzJlN2QzMik7ZGlzcGxheTpmbGV4O2FsaWduLWl0ZW1zOmNlbnRlcjtqdXN0aWZ5LWNvbnRlbnQ6Y2VudGVyOwogICAgICAgYm94LXNoYWRvdzowIDZweCAxNnB4IHJnYmEoNDYsMTI1LDUwLC40KTtib3JkZXI6NHB4IHNvbGlkICNmZmZ9CiAgLm1vZGFse3Bvc2l0aW9uOmZpeGVkO2luc2V0OjA7YmFja2dyb3VuZDpyZ2JhKDAsMCwwLC41NSk7ZGlzcGxheTpub25lO3otaW5kZXg6NTA7CiAgICAgICAgIGFsaWduLWl0ZW1zOmNlbnRlcjtqdXN0aWZ5LWNvbnRlbnQ6Y2VudGVyO3BhZGRpbmc6MjBweH0KICAubW9kYWwuc2hvd3tkaXNwbGF5OmZsZXh9CiAgLm1vZGFsIC5ib3h7YmFja2dyb3VuZDojZmZmO2JvcmRlci1yYWRpdXM6MjBweDtwYWRkaW5nOjI2cHg7dGV4dC1hbGlnbjpjZW50ZXI7bWF4LXdpZHRoOjM0MHB4O3dpZHRoOjEwMCV9CiAgLm1vZGFsIC5iaWd7Zm9udC1zaXplOjUycHh9CiAgLnRvYXN0e3Bvc2l0aW9uOmZpeGVkO2xlZnQ6NTAlO3RyYW5zZm9ybTp0cmFuc2xhdGVYKC01MCUpO2JvdHRvbToxMDRweDt6LWluZGV4OjYwO2JhY2tncm91bmQ6IzE3MzAxYjsKICAgICAgICAgY29sb3I6I2ZmZjtwYWRkaW5nOjEycHggMThweDtib3JkZXItcmFkaXVzOjEycHg7Zm9udC1zaXplOjE0cHg7ZGlzcGxheTpub25lO21heC13aWR0aDo5MnZ3O3RleHQtYWxpZ246Y2VudGVyfQogIC50b2FzdC5zaG93e2Rpc3BsYXk6YmxvY2t9CiAgaDIuc2Vje2ZvbnQtc2l6ZToxOHB4O21hcmdpbjo0cHggMnB4IDEycHh9Cjwvc3R5bGU+CjwvaGVhZD4KPGJvZHk+Cgo8ZGl2IGNsYXNzPSJ0b3BiYXIiPgogIDxkaXYgY2xhc3M9ImF2YXRhciIgaWQ9InRvcEF2YXRhciI+UjwvZGl2PgogIDxkaXYgY2xhc3M9IndobyI+CiAgICA8ZGl2IGNsYXNzPSJ1bmFtZSIgaWQ9InRvcE5hbWUiPkFkcyBDbGljazwvZGl2PgogICAgPHNwYW4gY2xhc3M9InBpbGwiIGlkPSJ0b3BCYWxhbmNlIj7gp7MgMC4wMCAoJDAuMDAwMCk8L3NwYW4+CiAgPC9kaXY+CiAgPGRpdiBzdHlsZT0iZm9udC1zaXplOjIycHgiPvCflJQ8L2Rpdj4KPC9kaXY+Cgo8IS0tIOCmueCni+CmriAtLT4KPHNlY3Rpb24gY2xhc3M9InBhZ2UgYWN0aXZlIiBpZD0icGFnZS1ob21lIj4KICA8ZGl2IGNsYXNzPSJoZXJvIj4KICAgIDxkaXYgY2xhc3M9ImJpcmQiPvCfppw8L2Rpdj4KICAgIDxkaXYgY2xhc3M9ImxhYmVsIj7gpobgpqrgpqjgpr7gprAg4Kau4KeL4KafIOCmhuCmr+CmvDwvZGl2PgogICAgPGRpdiBjbGFzcz0iYW1vdW50IiBpZD0iaG9tZUJhbGFuY2UiPuCnsyAwLjAwPC9kaXY+CiAgICA8c3BhbiBjbGFzcz0idXNkIiBpZD0iaG9tZVVzZCI+VVNEICgkMC4wMDAwKTwvc3Bhbj4KICAgIDxkaXYgY2xhc3M9ImJ0bnJvdyI+CiAgICAgIDxidXR0b24gY2xhc3M9ImJ0biBidG4tbGlnaHQiIG9uY2xpY2s9ImdvKCd0YXNrcycpIj7imqEg4KaV4Ka+4KacIOCmleCmsOCngeCmqDwvYnV0dG9uPgogICAgICA8YnV0dG9uIGNsYXNzPSJidG4gYnRuLWRhcmsiIG9uY2xpY2s9ImdvKCd3YWxsZXQnKSI+8J+StSDgpp/gpr7gppXgpr4g4Kak4KeB4Kay4KeB4KaoPC9idXR0b24+CiAgICA8L2Rpdj4KICA8L2Rpdj4KICA8ZGl2IGNsYXNzPSJncmlkMiI+CiAgICA8ZGl2IGNsYXNzPSJzdGF0Ij48ZGl2IGNsYXNzPSJpY28iPvCfkaU8L2Rpdj48ZGl2IGNsYXNzPSJjYXAiPuCmruCni+CmnyDgprDgp4fgpqvgpr7gprA8L2Rpdj48ZGl2IGNsYXNzPSJ2YWwiIGlkPSJob21lUmVmIj4wPC9kaXY+PC9kaXY+CiAgICA8ZGl2IGNsYXNzPSJzdGF0Ij48ZGl2IGNsYXNzPSJpY28iPvCfk4g8L2Rpdj48ZGl2IGNsYXNzPSJjYXAiPuCmhuCmnOCmleCnh+CmsCDgpoXgp43gpq/gpr7gpqEg4Kat4Ka/4KaJPC9kaXY+PGRpdiBjbGFzcz0idmFsIiBpZD0iaG9tZUFkcyI+MDwvZGl2PjwvZGl2PgogIDwvZGl2PgogIDxkaXYgY2xhc3M9ImNhcmQgcm93Y2FyZCIgb25jbGljaz0iY29weVJlZigpIiBzdHlsZT0iY3Vyc29yOnBvaW50ZXIiPgogICAgPGRpdiBzdHlsZT0iZm9udC1zaXplOjMwcHgiPvCfp5HigI3wn6Sd4oCN8J+nkTwvZGl2PgogICAgPGRpdiBjbGFzcz0iZ3JvdyI+PGgzPuCmrOCmqOCnjeCmp+CngeCmpuCnh+CmsCDgprDgp4fgpqvgpr7gprAg4KaV4Kaw4KeB4KaoPC9oMz4KICAgICAgPGRpdiBjbGFzcz0ibXV0ZWQiPuCmquCnjeCmsOCmpOCmvyDgprDgp4fgpqvgpr7gprDgp4cgPHNwYW4gY2xhc3M9ImdyZWVuIj7gp7MyMDwvc3Bhbj4g4Kas4KeL4Kao4Ka+4Ka4IOKAlCDgprLgpr/gpoLgppUg4KaV4Kaq4Ka/IOCmleCmsOCmpOCnhyDgpp/gp43gpq/gpr7gpqog4KaV4Kaw4KeB4KaoPC9kaXY+PC9kaXY+CiAgICA8ZGl2IGNsYXNzPSJncmVlbiIgc3R5bGU9ImZvbnQtc2l6ZToyMnB4Ij7igLo8L2Rpdj4KICA8L2Rpdj4KICA8ZGl2IGNsYXNzPSJjYXJkIj4KICAgIDxoMz7wn46vIOCmsOCnh+Cmq+CmvuCmsCDgpp/gpr7gprDgp43gppfgp4fgpp8g4Kaw4Ka/4KaT4Kav4Ka84Ka+4Kaw4KeN4KahPC9oMz4KICAgIDxwIGNsYXNzPSJtdXRlZCIgc3R5bGU9Im1hcmdpbi10b3A6NnB4Ij7gp6fgp6Yg4Kac4KaoIOCmsOCnh+Cmq+CmvuCmsCDgpqrgp4LgprDgpqMg4KaV4Kaw4Kay4KeH4KaHIOCmieCmh+CmpeCmoeCnjeCmsCDgpobgpqjgprLgppUg4Ka54Kas4KeH4KWkIOCmquCnjeCmsOCmpOCmvyDgprDgp4fgpqvgpr7gprDgp4cg4KezMjAg4Kas4KeL4Kao4Ka+4Ka4IOCmuOCmsOCmvuCmuOCmsOCmvyDgpqzgp43gpq/gpr7gprLgp4fgpqjgp43gprjgp4cg4Kav4KeL4KaXIOCmueCmr+CmvOClpDwvcD4KICAgIDxkaXYgY2xhc3M9ImJhciI+PGkgaWQ9InJlZkJhciIgc3R5bGU9IndpZHRoOjAlIj48L2k+PC9kaXY+CiAgICA8ZGl2IGNsYXNzPSJtdXRlZCIgaWQ9InJlZlByb2dyZXNzIj4wIC8gMTAg4Kaw4KeH4Kar4Ka+4KawPC9kaXY+CiAgPC9kaXY+Cjwvc2VjdGlvbj4KCjwhLS0g4KaF4KeN4Kav4Ka+4KahIC0tPgo8c2VjdGlvbiBjbGFzcz0icGFnZSIgaWQ9InBhZ2UtYWRzIj4KICA8aDIgY2xhc3M9InNlYyI+8J+TuiDgpoXgp43gpq/gpr7gpqEg4Kam4KeH4KaW4KeHIOCmhuCmr+CmvCDgppXgprDgp4Hgpqg8L2gyPgogIDxkaXYgaWQ9ImFkTGlzdCI+PC9kaXY+CiAgPHAgY2xhc3M9Im11dGVkIj7gpqrgp43gprDgpqTgpr/gpp/gpr8g4KaF4KeN4Kav4Ka+4KahIOCmuOCmruCnjeCmquCnguCmsOCnjeCmoyDgpqbgp4fgppbgprLgp4cg4KezMS4wMCDgpqzgp43gpq/gpr7gprLgp4fgpqjgp43gprjgp4cg4Kav4KeL4KaXIOCmueCmrOCnh+ClpCDgpqbgp4jgpqjgpr/gppUg4Kay4Ka/4Kau4Ka/4KafIOCmtuCnh+CmtyDgprngprLgp4cg4Kaq4Kaw4KeH4KawIOCmpuCmv+CmqCDgpobgpqzgpr7gprAg4Kam4KeH4KaW4Kak4KeHIOCmquCmvuCmsOCmrOCnh+CmqOClpDwvcD4KPC9zZWN0aW9uPgoKPCEtLSDgppXgpr7gppwgLS0+CjxzZWN0aW9uIGNsYXNzPSJwYWdlIiBpZD0icGFnZS10YXNrcyI+CiAgPGgyIGNsYXNzPSJzZWMiPvCfjq8g4Kau4Ka+4KaH4KaV4KeN4Kaw4KeLIOCmleCmvuCmnDwvaDI+CiAgPGRpdiBpZD0idGFza0xpc3QiPjxwIGNsYXNzPSJtdXRlZCI+4KaV4Ka+4KacIOCmsuCni+CmoSDgprngpprgp43gppvgp4cuLi48L3A+PC9kaXY+Cjwvc2VjdGlvbj4KCjwhLS0g4KaT4Kav4Ka84Ka+4Kay4KeH4KafIC0tPgo8c2VjdGlvbiBjbGFzcz0icGFnZSIgaWQ9InBhZ2Utd2FsbGV0Ij4KICA8aDIgY2xhc3M9InNlYyI+8J+RmyDgppPgpq/gprzgpr7gprLgp4fgpp88L2gyPgogIDxkaXYgY2xhc3M9ImNhcmQiPgogICAgPGRpdiBjbGFzcz0iY29uZCI+PHNwYW4+4Kau4KeL4KafIOCmrOCnjeCmr+CmvuCmsuCnh+CmqOCnjeCmuDwvc3Bhbj48YiBjbGFzcz0iZ3JlZW4iIGlkPSJ3YWxCYWxhbmNlIj7gp7MgMC4wMDwvYj48L2Rpdj4KICAgIDxkaXYgY2xhc3M9ImNvbmQiPjxzcGFuPuCmuOCmsOCnjeCmrOCmqOCmv+CmruCnjeCmqCDgpongpofgpqXgpqHgp43gprA8L3NwYW4+PGI+4KezMzAwPC9iPjwvZGl2PgogICAgPGRpdiBjbGFzcz0iY29uZCI+PHNwYW4+4Kaw4KeH4Kar4Ka+4KawIOCmtuCmsOCnjeCmpCAo4KaV4Kau4Kaq4KaV4KeN4Ka34KeHIOCnp+CnpiDgppzgpqgpPC9zcGFuPjxiIGlkPSJ3YWxSZWYiPjAgLyAxMDwvYj48L2Rpdj4KICA8L2Rpdj4KICA8ZGl2IGNsYXNzPSJjYXJkIj4KICAgIDxoMz7gpqrgp4fgpq7gp4fgpqjgp43gpp8g4Kau4KeH4Kal4KahPC9oMz4KICAgIDxkaXYgY2xhc3M9Im1ldGhvZHMiPgogICAgICA8ZGl2IGNsYXNzPSJtZXRob2Qgc2VsIiBkYXRhLW09ImJrYXNoIiBvbmNsaWNrPSJwaWNrTWV0aG9kKHRoaXMpIj7wn5OxPGJyPmJLYXNoPC9kaXY+CiAgICAgIDxkaXYgY2xhc3M9Im1ldGhvZCIgZGF0YS1tPSJuYWdhZCIgb25jbGljaz0icGlja01ldGhvZCh0aGlzKSI+8J+Tsjxicj5OYWdhZDwvZGl2PgogICAgICA8ZGl2IGNsYXNzPSJtZXRob2QiIGRhdGEtbT0iYmluYW5jZSIgb25jbGljaz0icGlja01ldGhvZCh0aGlzKSI+8J+qmTxicj5CaW5hbmNlIFVTRFQ8L2Rpdj4KICAgIDwvZGl2PgogICAgPGxhYmVsIGNsYXNzPSJtdXRlZCIgaWQ9ImFjY0xhYmVsIj5iS2FzaCDgpqjgpq7gp43gpqzgprA8L2xhYmVsPgogICAgPGlucHV0IGlkPSJhY2NJbnB1dCIgcGxhY2Vob2xkZXI9IjAxWFhYWFhYWFhYIiBpbnB1dG1vZGU9InRlbCI+CiAgICA8bGFiZWwgY2xhc3M9Im11dGVkIj7gpqrgprDgpr/gpq7gpr7gpqMgKOCmn+CmvuCmleCmvik8L2xhYmVsPgogICAgPGRpdiBjbGFzcz0icHJlc2V0cyI+CiAgICAgIDxidXR0b24gY2xhc3M9InByZXNldCIgb25jbGljaz0ic2V0QW10KDMwMCkiPuCnszMwMDwvYnV0dG9uPgogICAgICA8YnV0dG9uIGNsYXNzPSJwcmVzZXQiIG9uY2xpY2s9InNldEFtdCg1MDApIj7gp7M1MDA8L2J1dHRvbj4KICAgICAgPGJ1dHRvbiBjbGFzcz0icHJlc2V0IiBvbmNsaWNrPSJzZXRBbXQoMTAwMCkiPuCnszEwMDA8L2J1dHRvbj4KICAgIDwvZGl2PgogICAgPGlucHV0IGlkPSJhbXRJbnB1dCIgdHlwZT0ibnVtYmVyIiBwbGFjZWhvbGRlcj0iMzAwIj4KICAgIDxidXR0b24gY2xhc3M9ImJ0biBidG4tZ3JlZW4iIG9uY2xpY2s9IndpdGhkcmF3KCkiPvCfkrUg4KaJ4KaH4Kal4Kah4KeN4KawIOCmleCmsOCngeCmqDwvYnV0dG9uPgogIDwvZGl2Pgo8L3NlY3Rpb24+Cgo8IS0tIOCmquCnjeCmsOCni+Cmq+CmvuCmh+CmsiAtLT4KPHNlY3Rpb24gY2xhc3M9InBhZ2UiIGlkPSJwYWdlLXByb2ZpbGUiPgogIDxkaXYgY2xhc3M9ImNhcmQgcHJvZmlsZS1oZWFkIj4KICAgIDxkaXYgY2xhc3M9ImF2YXRhciIgaWQ9InByb2ZBdmF0YXIiPlI8L2Rpdj4KICAgIDxoMiBpZD0icHJvZk5hbWUiPuCmrOCnjeCmr+CmrOCmueCmvuCmsOCmleCmvuCmsOCngDwvaDI+CiAgICA8ZGl2IGNsYXNzPSJncmVlbiIgaWQ9InByb2ZVc2VyIj5AdXNlcm5hbWU8L2Rpdj4KICAgIDxkaXYgc3R5bGU9Im1hcmdpbi10b3A6MTBweCI+PHNwYW4gY2xhc3M9InBpbGwiIGlkPSJwcm9mSWQiPuCmhuCmh+CmoeCmvzog4oCUPC9zcGFuPjwvZGl2PgogIDwvZGl2PgogIDxkaXYgY2xhc3M9ImdyaWQzIj4KICAgIDxkaXYgY2xhc3M9InN0YXQiPjxkaXYgY2xhc3M9ImljbyI+8J+SsDwvZGl2PjxkaXYgY2xhc3M9ImNhcCI+4Kau4KeL4KafIOCmrOCnjeCmr+CmvuCmsuCnh+CmqOCnjeCmuDwvZGl2PjxkaXYgY2xhc3M9InZhbCIgaWQ9InN0QmFsIj7gp7MwPC9kaXY+PC9kaXY+CiAgICA8ZGl2IGNsYXNzPSJzdGF0Ij48ZGl2IGNsYXNzPSJpY28iPvCfkrU8L2Rpdj48ZGl2IGNsYXNzPSJjYXAiPuCmn+Cni+Cmn+CmvuCmsiDgpqHgprLgpr7gprA8L2Rpdj48ZGl2IGNsYXNzPSJ2YWwiIGlkPSJzdFVzZCI+JDA8L2Rpdj48L2Rpdj4KICAgIDxkaXYgY2xhc3M9InN0YXQiPjxkaXYgY2xhc3M9ImljbyI+8J+RpTwvZGl2PjxkaXYgY2xhc3M9ImNhcCI+4Kaf4KeL4Kaf4Ka+4KayIOCmsOCnh+Cmq+CmvuCmsDwvZGl2PjxkaXYgY2xhc3M9InZhbCIgaWQ9InN0UmVmIj4wPC9kaXY+PC9kaXY+CiAgICA8ZGl2IGNsYXNzPSJzdGF0Ij48ZGl2IGNsYXNzPSJpY28iPvCfjq88L2Rpdj48ZGl2IGNsYXNzPSJjYXAiPuCmn+Cni+Cmn+CmvuCmsiDgpp/gpr7gprjgp43gppU8L2Rpdj48ZGl2IGNsYXNzPSJ2YWwiIGlkPSJzdFRhc2siPjA8L2Rpdj48L2Rpdj4KICAgIDxkaXYgY2xhc3M9InN0YXQiPjxkaXYgY2xhc3M9ImljbyI+8J+SszwvZGl2PjxkaXYgY2xhc3M9ImNhcCI+4Kaf4KeL4Kaf4Ka+4KayIOCmieCmh+CmpeCmoeCnjeCmsDwvZGl2PjxkaXYgY2xhc3M9InZhbCIgaWQ9InN0V2QiPuCnszA8L2Rpdj48L2Rpdj4KICAgIDxkaXYgY2xhc3M9InN0YXQiPjxkaXYgY2xhc3M9ImljbyI+8J+TujwvZGl2PjxkaXYgY2xhc3M9ImNhcCI+4Kaf4KeL4Kaf4Ka+4KayIOCmrOCmv+CmnOCnjeCmnuCmvuCmquCmqDwvZGl2PjxkaXYgY2xhc3M9InZhbCIgaWQ9InN0QWRzIj4wPC9kaXY+PC9kaXY+CiAgPC9kaXY+CiAgPGRpdiBjbGFzcz0iY2FyZCI+CiAgICA8aDMgc3R5bGU9Im1hcmdpbi1ib3R0b206MTBweCI+8J+TliDgppXgpr7gppzgp4fgprAg4Kao4Ka/4Kav4Ka84KauIOCmkyDgprbgprDgp43gpqTgpr7gpqzgprLgp4A8L2gzPgogICAgPHVsIGNsYXNzPSJydWxlcyI+CiAgICAgIDxsaT7gpqrgp43gprDgpqTgpr/gpp/gpr8g4KaF4KeN4Kav4Ka+4KahIOCmuOCmruCnjeCmquCnguCmsOCnjeCmoyDgpqbgp4fgppbgprLgp4fgpocg4KezMS4wMCDgpqrgpr7gpqzgp4fgpqgsIOCmruCmvuCmneCmquCmpeCnhyDgpqzgpqjgp43gpqcg4KaV4Kaw4Kay4KeHIOCmn+CmvuCmleCmviDgpq/gp4vgppcg4Ka54Kas4KeHIOCmqOCmvuClpDwvbGk+CiAgICAgIDxsaT7gpq7gpr7gpofgppXgp43gprDgp4sg4KaV4Ka+4Kac4KeH4KawIOCmquCnjeCmsOCngeCmqyDgprjgpqDgpr/gppUg4Ka54Kak4KeHIOCmueCmrOCnhzsg4Kat4KeB4KayIOCmrOCmviDgpqjgppXgprIg4Kaq4KeN4Kaw4KeB4KarIOCmpuCmv+CmsuCnhyDgppXgpr7gppwg4Kas4Ka+4Kak4Ka/4KayIOCmueCmrOCnh+ClpDwvbGk+CiAgICAgIDxsaT7gprjgprDgp43gpqzgpqjgpr/gpq7gp43gpqgg4KaJ4KaH4Kal4Kah4KeN4KawIOCnszMwMCDgpo/gpqzgpoIg4KaV4Kau4Kaq4KaV4KeN4Ka34KeHIOCnp+CnpiDgppzgpqgg4Kaw4KeH4Kar4Ka+4KawIOCmpeCmvuCmleCmpOCnhyDgprngpqzgp4fgpaQ8L2xpPgogICAgICA8bGk+4Kaq4KeN4Kaw4Kak4Ka/IOCmuOCmq+CmsiDgprDgp4fgpqvgpr7gprDgp4cg4KezMjAg4Kas4KeL4Kao4Ka+4Ka4IOCmquCmvuCmrOCnh+CmqOClpCDgpqjgpr/gppzgp4fgprAg4KaF4KeN4Kav4Ka+4KaV4Ka+4KaJ4Kao4KeN4KafIOCmpuCmv+Cmr+CmvOCnhyDgpqjgpr/gppzgp4fgppXgp4cg4Kaw4KeH4Kar4Ka+4KawIOCmleCmsOCmviDgpq/gpr7gpqzgp4cg4Kao4Ka+4KWkPC9saT4KICAgICAgPGxpPuCmj+CmleCmnOCmqCDgpqzgp43gpq/gpqzgprngpr7gprDgppXgpr7gprDgp4Ag4KaP4KaV4Kaf4Ka/IOCmheCnjeCmr+CmvuCmleCmvuCmieCmqOCnjeCmn+CmhyDgpqzgp43gpq/gpqzgprngpr7gprAg4KaV4Kaw4Kak4KeHIOCmquCmvuCmsOCmrOCnh+CmqDsg4KaP4KaV4Ka+4Kan4Ka/4KaVIOCmheCnjeCmr+CmvuCmleCmvuCmieCmqOCnjeCmnyDgpqfgprDgpr4g4Kaq4Kah4Ka84Kay4KeHIOCmrOCnjeCmr+CmvuCmsuCnh+CmqOCnjeCmuCDgpqzgpr7gpqTgpr/gprIg4Ka54Kak4KeHIOCmquCmvuCmsOCnh+ClpDwvbGk+CiAgICAgIDxsaT7gpongpofgpqXgpqHgp43gprAg4Kaw4Ka/4KaV4KeL4Kav4Ka84KeH4Ka44KeN4Kaf4KeH4KawIOCmquCmsCDgpoXgp43gpq/gpr7gpqHgpq7gpr/gpqgg4Kav4Ka+4Kaa4Ka+4KaHIOCmleCmsOCnhyBiS2FzaC9OYWdhZC9CaW5hbmNlLeCmjyDgpqrgp4fgpq7gp4fgpqjgp43gpp8g4Kaq4Ka+4Kag4Ka+4Kas4KeH4KWkPC9saT4KICAgICAgPGxpPuCmreCngeCmsiDgpqjgpq7gp43gpqzgprAg4Kas4Ka+IOCmheCnjeCmr+CmvuCmoeCnjeCmsOCnh+CmuCDgpqbgpr/gprLgp4cg4Kaq4KeH4Kau4KeH4Kao4KeN4KafIOCmueCmvuCmsOCmvuCmsuCnhyDgppXgprDgp43gpqTgp4PgpqrgppXgp43gprcg4Kam4Ka+4Kav4Ka84KeAIOCmpeCmvuCmleCmrOCnhyDgpqjgpr7gpaQ8L2xpPgogICAgPC91bD4KICA8L2Rpdj4KPC9zZWN0aW9uPgoKPG5hdiBjbGFzcz0idGFiYmFyIj4KICA8YnV0dG9uIGNsYXNzPSJ0YWIgYWN0aXZlIiBkYXRhLXA9ImhvbWUiIG9uY2xpY2s9ImdvKCdob21lJykiPjxzcGFuIGNsYXNzPSJpY28iPvCfj6A8L3NwYW4+4Ka54KeL4KauPC9idXR0b24+CiAgPGJ1dHRvbiBjbGFzcz0idGFiIiBkYXRhLXA9ImFkcyIgb25jbGljaz0iZ28oJ2FkcycpIj48c3BhbiBjbGFzcz0iaWNvIj7ilrbvuI88L3NwYW4+4KaF4KeN4Kav4Ka+4KahPC9idXR0b24+CiAgPGJ1dHRvbiBjbGFzcz0idGFiIGNlbnRlciIgZGF0YS1wPSJ0YXNrcyIgb25jbGljaz0iZ28oJ3Rhc2tzJykiPjxzcGFuIGNsYXNzPSJpY28iPuKHqjwvc3Bhbj7gppXgpr7gppw8L2J1dHRvbj4KICA8YnV0dG9uIGNsYXNzPSJ0YWIiIGRhdGEtcD0id2FsbGV0IiBvbmNsaWNrPSJnbygnd2FsbGV0JykiPjxzcGFuIGNsYXNzPSJpY28iPvCfkZs8L3NwYW4+4KaT4Kav4Ka84Ka+4Kay4KeH4KafPC9idXR0b24+CiAgPGJ1dHRvbiBjbGFzcz0idGFiIiBkYXRhLXA9InByb2ZpbGUiIG9uY2xpY2s9ImdvKCdwcm9maWxlJykiPjxzcGFuIGNsYXNzPSJpY28iPvCfkaQ8L3NwYW4+4Kaq4KeN4Kaw4KeL4Kar4Ka+4KaH4KayPC9idXR0b24+CjwvbmF2PgoKPGRpdiBjbGFzcz0ibW9kYWwiIGlkPSJhZE1vZGFsIj48ZGl2IGNsYXNzPSJib3giPgogIDxkaXYgY2xhc3M9ImJpZyI+8J+TujwvZGl2PgogIDxoMyBpZD0iYWRNb2RhbFRpdGxlIiBzdHlsZT0ibWFyZ2luOjEwcHggMCI+4KaF4KeN4Kav4Ka+4KahIOCmmuCmsuCmm+Cnhy4uLjwvaDM+CiAgPHAgY2xhc3M9Im11dGVkIiBpZD0iYWRNb2RhbFRleHQiPuCmheCmqOCngeCml+CnjeCmsOCmuSDgppXgprDgp4cg4KaF4Kaq4KeH4KaV4KeN4Ka34Ka+IOCmleCmsOCngeCmqDwvcD4KICA8ZGl2IGNsYXNzPSJhbW91bnQgZ3JlZW4iIGlkPSJhZENvdW50IiBzdHlsZT0iZm9udC1zaXplOjQwcHg7Zm9udC13ZWlnaHQ6ODAwO21hcmdpbjoxMnB4IDAiPjU8L2Rpdj4KPC9kaXY+PC9kaXY+CjxkaXYgY2xhc3M9InRvYXN0IiBpZD0idG9hc3QiPjwvZGl2PgoKPHNjcmlwdD4KLyogPT09PT0gQUQgQ09ORklHOiBla2hhbmUgbmlqZXIgYWQgbmV0d29yayB6b25lIElEIGJvc2FvID09PT09CiAgIFpvbmUgSUQga2hhbGkgdGhha2xlIGRlbW8gY291bnRkb3duIGRla2hhYmUgKHRlc3QgbW9kZSkuCiAgIE1vbmV0YWc6IHpvbmUgaWQsIEdpZ2FwdWI6IHByb2plY3QgaWQsIEFkc2dyYW06IGJsb2NrIGlkLCBBZHN0ZXJyYTogZGlyZWN0IGxpbmsgKi8KY29uc3QgQURfQ09ORklHID0gewogIG1vbmV0YWc6ICB7IHpvbmVJZDogIjEyNjAxMTMyIiB9LAogIGdpZ2FwdWI6ICB7IHpvbmVJZDogIiIgfSwKICBhZHNncmFtOiAgeyB6b25lSWQ6ICIiIH0sCiAgYWRzdGVycmE6IHsgem9uZUlkOiAiIiB9Cn07CmNvbnN0IEFEX05FVFdPUktTID0gWwogIHsgaWQ6Im1vbmV0YWciLCAgbmFtZToiTW9uZXRhZyIsICBpY29uOiLwn5+iIiB9LAogIHsgaWQ6ImdpZ2FwdWIiLCAgbmFtZToiR2lnYXB1YiIsICBpY29uOiLwn5S1IiB9LAogIHsgaWQ6ImFkc2dyYW0iLCAgbmFtZToiQWRzZ3JhbSIsICBpY29uOiLwn5+jIiB9LAogIHsgaWQ6ImFkc3RlcnJhIiwgbmFtZToiQWRzdGVycmEiLCBpY29uOiLwn5+gIiB9Cl07CmNvbnN0IEJPVF9VU0VSTkFNRSA9ICJyZWFsYWRzY2xpY2tib3QiOyAvLyBub3R1biBib3QgaG9sZSBla2hhbmUgdXNlcm5hbWUgYm9kbGFvCgpjb25zdCB0ZyA9IHdpbmRvdy5UZWxlZ3JhbSAmJiB3aW5kb3cuVGVsZWdyYW0uV2ViQXBwOwppZiAodGcpIHsgdGcucmVhZHkoKTsgdGcuZXhwYW5kKCk7IH0KY29uc3QgdGdVc2VyID0gKHRnICYmIHRnLmluaXREYXRhVW5zYWZlICYmIHRnLmluaXREYXRhVW5zYWZlLnVzZXIpIHx8IG51bGw7CmNvbnN0IG1lID0gewogIHVpZDogdGdVc2VyID8gdGdVc2VyLmlkIDogMTAwMDAxLCAgICAgICAgICAgICAgICAgICAgICAgLy8gZGVtbyBmYWxsYmFjawogIG5hbWU6IHRnVXNlciA/ICh0Z1VzZXIuZmlyc3RfbmFtZSB8fCAiIikgOiAiRGVtbyBVc2VyIiwKICB1c2VybmFtZTogdGdVc2VyID8gKHRnVXNlci51c2VybmFtZSB8fCAiIikgOiAiZGVtb191c2VyIgp9OwpmdW5jdGlvbiByZWZlcnJlcklkKCl7CiAgY29uc3Qgc3AgPSAodGcgJiYgdGcuaW5pdERhdGFVbnNhZmUgJiYgdGcuaW5pdERhdGFVbnNhZmUuc3RhcnRfcGFyYW0pIHx8ICIiOwogIGNvbnN0IHEgPSBuZXcgVVJMU2VhcmNoUGFyYW1zKGxvY2F0aW9uLnNlYXJjaCkuZ2V0KCJzdGFydGFwcCIpIHx8ICIiOwogIGNvbnN0IG0gPSAoc3AgfHwgcSkubWF0Y2goL15yZWZfKFxkKykkLyk7CiAgcmV0dXJuIG0gPyBwYXJzZUludChtWzFdKSA6IG51bGw7Cn0KbGV0IHN0YXRlID0gbnVsbCwgbWV0aG9kID0gImJrYXNoIjsKCmZ1bmN0aW9uIHRvYXN0KG1zZyl7CiAgY29uc3QgdCA9IGRvY3VtZW50LmdldEVsZW1lbnRCeUlkKCJ0b2FzdCIpOwogIHQudGV4dENvbnRlbnQgPSBtc2c7IHQuY2xhc3NMaXN0LmFkZCgic2hvdyIpOwogIHNldFRpbWVvdXQoKCk9PnQuY2xhc3NMaXN0LnJlbW92ZSgic2hvdyIpLCAzNDAwKTsKfQphc3luYyBmdW5jdGlvbiBhcGkocGF0aCwgYm9keSl7CiAgY29uc3Qgb3B0ID0gYm9keSA/IHttZXRob2Q6IlBPU1QiLCBoZWFkZXJzOnsiQ29udGVudC1UeXBlIjoiYXBwbGljYXRpb24vanNvbiJ9LAogICAgICAgICAgICAgICAgICAgICAgYm9keTogSlNPTi5zdHJpbmdpZnkoT2JqZWN0LmFzc2lnbih7dWlkOm1lLnVpZCwgbmFtZTptZS5uYW1lLAogICAgICAgICAgICAgICAgICAgICAgICB1c2VybmFtZTptZS51c2VybmFtZSwgaW5pdERhdGE6IHRnID8gdGcuaW5pdERhdGEgOiAiIn0sIGJvZHkpKX0KICAgICAgICAgICAgICAgICAgIDoge307CiAgY29uc3QgciA9IGF3YWl0IGZldGNoKHBhdGgsIG9wdCk7CiAgcmV0dXJuIHIuanNvbigpOwp9CmZ1bmN0aW9uIGdvKHBhZ2UpewogIGRvY3VtZW50LnF1ZXJ5U2VsZWN0b3JBbGwoIi5wYWdlIikuZm9yRWFjaChwPT5wLmNsYXNzTGlzdC5yZW1vdmUoImFjdGl2ZSIpKTsKICBkb2N1bWVudC5nZXRFbGVtZW50QnlJZCgicGFnZS0iK3BhZ2UpLmNsYXNzTGlzdC5hZGQoImFjdGl2ZSIpOwogIGRvY3VtZW50LnF1ZXJ5U2VsZWN0b3JBbGwoIi50YWIiKS5mb3JFYWNoKHQ9PnQuY2xhc3NMaXN0LnRvZ2dsZSgiYWN0aXZlIiwgdC5kYXRhc2V0LnA9PT1wYWdlKSk7CiAgd2luZG93LnNjcm9sbFRvKDAsMCk7Cn0KY29uc3QgZm10ID0gbiA9PiAi4KezICIgKyBOdW1iZXIobikudG9GaXhlZCgyKTsKCmZ1bmN0aW9uIHJlbmRlcigpewogIGlmICghc3RhdGUpIHJldHVybjsKICBjb25zdCBzID0gc3RhdGU7CiAgZG9jdW1lbnQuZ2V0RWxlbWVudEJ5SWQoInRvcE5hbWUiKS50ZXh0Q29udGVudCA9IG1lLnVzZXJuYW1lID8gIkAiK21lLnVzZXJuYW1lIDogbWUubmFtZTsKICBkb2N1bWVudC5nZXRFbGVtZW50QnlJZCgidG9wQXZhdGFyIikudGV4dENvbnRlbnQgPSAobWUubmFtZXx8IlIiKVswXS50b1VwcGVyQ2FzZSgpOwogIGRvY3VtZW50LmdldEVsZW1lbnRCeUlkKCJ0b3BCYWxhbmNlIikudGV4dENvbnRlbnQgPSBmbXQocy5iYWxhbmNlKSArICIgKCQiK3MudXNkLnRvRml4ZWQoNCkrIikiOwogIGRvY3VtZW50LmdldEVsZW1lbnRCeUlkKCJob21lQmFsYW5jZSIpLnRleHRDb250ZW50ID0gZm10KHMuYmFsYW5jZSk7CiAgZG9jdW1lbnQuZ2V0RWxlbWVudEJ5SWQoImhvbWVVc2QiKS50ZXh0Q29udGVudCA9ICJVU0QgKCQiK3MudXNkLnRvRml4ZWQoNCkrIikiOwogIGRvY3VtZW50LmdldEVsZW1lbnRCeUlkKCJob21lUmVmIikudGV4dENvbnRlbnQgPSBzLnJlZmVycmFsczsKICBkb2N1bWVudC5nZXRFbGVtZW50QnlJZCgiaG9tZUFkcyIpLnRleHRDb250ZW50ID0KICAgIE9iamVjdC52YWx1ZXMocy5hZHNfdG9kYXkpLnJlZHVjZSgoYSxiKT0+YStiLDApOwogIGRvY3VtZW50LmdldEVsZW1lbnRCeUlkKCJyZWZCYXIiKS5zdHlsZS53aWR0aCA9CiAgICBNYXRoLm1pbigxMDAsIHMucmVmZXJyYWxzL3MubWluX3JlZmVycmFscyoxMDApICsgIiUiOwogIGRvY3VtZW50LmdldEVsZW1lbnRCeUlkKCJyZWZQcm9ncmVzcyIpLnRleHRDb250ZW50ID0KICAgIHMucmVmZXJyYWxzICsgIiAvICIgKyBzLm1pbl9yZWZlcnJhbHMgKyAiIOCmsOCnh+Cmq+CmvuCmsCI7CiAgZG9jdW1lbnQuZ2V0RWxlbWVudEJ5SWQoIndhbEJhbGFuY2UiKS50ZXh0Q29udGVudCA9IGZtdChzLmJhbGFuY2UpOwogIGRvY3VtZW50LmdldEVsZW1lbnRCeUlkKCJ3YWxSZWYiKS50ZXh0Q29udGVudCA9IHMucmVmZXJyYWxzICsgIiAvICIgKyBzLm1pbl9yZWZlcnJhbHM7CiAgZG9jdW1lbnQuZ2V0RWxlbWVudEJ5SWQoInByb2ZBdmF0YXIiKS50ZXh0Q29udGVudCA9IChtZS5uYW1lfHwiUiIpWzBdLnRvVXBwZXJDYXNlKCk7CiAgZG9jdW1lbnQuZ2V0RWxlbWVudEJ5SWQoInByb2ZOYW1lIikudGV4dENvbnRlbnQgPSBtZS5uYW1lIHx8ICLgpqzgp43gpq/gpqzgprngpr7gprDgppXgpr7gprDgp4AiOwogIGRvY3VtZW50LmdldEVsZW1lbnRCeUlkKCJwcm9mVXNlciIpLnRleHRDb250ZW50ID0gbWUudXNlcm5hbWUgPyAiQCIrbWUudXNlcm5hbWUgOiAiIjsKICBkb2N1bWVudC5nZXRFbGVtZW50QnlJZCgicHJvZklkIikudGV4dENvbnRlbnQgPSAi4KaG4KaH4Kah4Ka/OiAiICsgbWUudWlkOwogIGRvY3VtZW50LmdldEVsZW1lbnRCeUlkKCJzdEJhbCIpLnRleHRDb250ZW50ID0gZm10KHMuYmFsYW5jZSk7CiAgZG9jdW1lbnQuZ2V0RWxlbWVudEJ5SWQoInN0VXNkIikudGV4dENvbnRlbnQgPSAiJCIrcy51c2QudG9GaXhlZCg0KTsKICBkb2N1bWVudC5nZXRFbGVtZW50QnlJZCgic3RSZWYiKS50ZXh0Q29udGVudCA9IHMucmVmZXJyYWxzOwogIGRvY3VtZW50LmdldEVsZW1lbnRCeUlkKCJzdFRhc2siKS50ZXh0Q29udGVudCA9IHMudGFza3NfZG9uZTsKICBkb2N1bWVudC5nZXRFbGVtZW50QnlJZCgic3RXZCIpLnRleHRDb250ZW50ID0gZm10KHMudG90YWxfd2l0aGRyYXcpOwogIGRvY3VtZW50LmdldEVsZW1lbnRCeUlkKCJzdEFkcyIpLnRleHRDb250ZW50ID0gcy50b3RhbF9hZHM7CiAgcmVuZGVyQWRzKCk7Cn0KZnVuY3Rpb24gcmVuZGVyQWRzKCl7CiAgY29uc3QgYm94ID0gZG9jdW1lbnQuZ2V0RWxlbWVudEJ5SWQoImFkTGlzdCIpOwogIGJveC5pbm5lckhUTUwgPSBBRF9ORVRXT1JLUy5tYXAobj0+ewogICAgY29uc3Qgc2VlbiA9IHN0YXRlLmFkc190b2RheVtuLmlkXSB8fCAwLCBsaW0gPSBzdGF0ZS5hZF9saW1pdHNbbi5pZF07CiAgICBjb25zdCBkb25lID0gc2VlbiA+PSBsaW07CiAgICByZXR1cm4gYDxkaXYgY2xhc3M9ImNhcmQgYWRjYXJkIj4KICAgICAgPGRpdiBjbGFzcz0iaGVhZCI+PGRpdiBjbGFzcz0iYWRsb2dvIj4ke24uaWNvbn08L2Rpdj4KICAgICAgICA8ZGl2IGNsYXNzPSJncm93Ij48aDM+JHtuLm5hbWV9PC9oMz4KICAgICAgICA8ZGl2IGNsYXNzPSJtdXRlZCI+4Kaq4KeN4Kaw4Kak4Ka/IOCmreCmv+CmiSA8c3BhbiBjbGFzcz0iZ3JlZW4iPuCnsyR7c3RhdGUuYWRfcmV3YXJkLnRvRml4ZWQoMil9PC9zcGFuPjwvZGl2PjwvZGl2PgogICAgICAgIDxiPiR7c2Vlbn0vJHtsaW19PC9iPjwvZGl2PgogICAgICA8ZGl2IGNsYXNzPSJiYXIiPjxpIHN0eWxlPSJ3aWR0aDoke2xpbT9zZWVuL2xpbSoxMDA6MH0lIj48L2k+PC9kaXY+CiAgICAgIDxidXR0b24gY2xhc3M9ImJ0biBidG4tZ3JlZW4iICR7ZG9uZT8iZGlzYWJsZWQiOiIifSBvbmNsaWNrPSJ3YXRjaEFkKCcke24uaWR9JykiPgogICAgICAgICR7ZG9uZSA/ICLgpobgppzgppXgp4fgprAg4Kay4Ka/4Kau4Ka/4KafIOCmtuCnh+CmtyIgOiAi4pa277iPIOCmheCnjeCmr+CmvuCmoSDgpqbgp4fgppbgp4HgpqgifTwvYnV0dG9uPjwvZGl2PmA7CiAgfSkuam9pbigiIik7Cn0KYXN5bmMgZnVuY3Rpb24gbG9hZFRhc2tzKCl7CiAgY29uc3QgciA9IGF3YWl0IGFwaSgiL2FwaS90YXNrcyIpOwogIGNvbnN0IGJveCA9IGRvY3VtZW50LmdldEVsZW1lbnRCeUlkKCJ0YXNrTGlzdCIpOwogIGlmICghci5vayB8fCAhci50YXNrcy5sZW5ndGgpeyBib3guaW5uZXJIVE1MID0gJzxwIGNsYXNzPSJtdXRlZCI+4KaP4KaW4KaoIOCmleCni+CmqOCniyDgppXgpr7gppwg4Kao4KeH4KaH4KWkIOCmquCmsOCnhyDgpobgpqzgpr7gprAg4Kam4KeH4KaW4KeB4Kao4KWkPC9wPic7IHJldHVybjsgfQogIGJveC5pbm5lckhUTUwgPSByLnRhc2tzLm1hcCh0PT5gPGRpdiBjbGFzcz0iY2FyZCB0YXNrY2FyZCI+CiAgICA8aDM+JHt0LnRpdGxlfSA8c3BhbiBjbGFzcz0iZ3JlZW4iPuKAlCDgp7Mke051bWJlcih0LnJld2FyZCkudG9GaXhlZCgyKX08L3NwYW4+PC9oMz4KICAgIDxwIGNsYXNzPSJtdXRlZCI+JHt0LmRlc2NyaXB0aW9ufHwiIn08L3A+CiAgICAke3QubGluayA/IGA8cCBzdHlsZT0ibWFyZ2luOjhweCAwIj48YSBocmVmPSIke3QubGlua30iIHRhcmdldD0iX2JsYW5rIiByZWw9Im5vb3BlbmVyIj4ke3QubGlua308L2E+PC9wPmAgOiAiIn0KICAgIDx0ZXh0YXJlYSBpZD0icHJvb2YtJHt0LmlkfSIgcm93cz0iMiIgcGxhY2Vob2xkZXI9IuCmquCnjeCmsOCngeCmqyDgprLgpr/gppbgp4HgpqggKOCmuOCnjeCmleCnjeCmsOCmv+CmqOCmtuCmn+Cnh+CmsCDgpqzgpr/gpqzgprDgpqMgLyDgpofgpongppzgpr7gprDgpqjgp4fgpq4pIj48L3RleHRhcmVhPgogICAgPGJ1dHRvbiBjbGFzcz0iYnRuIGJ0bi1ncmVlbiIgb25jbGljaz0ic3VibWl0UHJvb2YoJHt0LmlkfSkiPuCmquCnjeCmsOCngeCmqyDgppzgpq7gpr4g4Kam4Ka/4KaoPC9idXR0b24+PC9kaXY+YCkuam9pbigiIik7Cn0KYXN5bmMgZnVuY3Rpb24gc3VibWl0UHJvb2YodGFza0lkKXsKICBjb25zdCBwcm9vZiA9IGRvY3VtZW50LmdldEVsZW1lbnRCeUlkKCJwcm9vZi0iK3Rhc2tJZCkudmFsdWUudHJpbSgpOwogIGlmICghcHJvb2YpIHJldHVybiB0b2FzdCgi4KaG4KaX4KeHIOCmquCnjeCmsOCngeCmqyDgprLgpr/gppbgp4HgpqgiKTsKICBjb25zdCByID0gYXdhaXQgYXBpKCIvYXBpL3Byb29mIiwge3Rhc2tfaWQ6dGFza0lkLCBwcm9vZn0pOwogIHRvYXN0KHIub2sgPyByLm1lc3NhZ2UgOiByLmVycm9yKTsKICBpZiAoci5vaykgZG9jdW1lbnQuZ2V0RWxlbWVudEJ5SWQoInByb29mLSIrdGFza0lkKS52YWx1ZSA9ICIiOwp9CmFzeW5jIGZ1bmN0aW9uIHdhdGNoQWQobmV0d29yayl7CiAgY29uc3QgY2ZnID0gQURfQ09ORklHW25ldHdvcmtdOwogIGlmIChuZXR3b3JrID09PSAibW9uZXRhZyIgJiYgY2ZnLnpvbmVJZCAmJiB0eXBlb2Ygd2luZG93WyJzaG93XyIrY2ZnLnpvbmVJZF0gPT09ICJmdW5jdGlvbiIpewogICAgdHJ5IHsKICAgICAgYXdhaXQgd2luZG93WyJzaG93XyIrY2ZnLnpvbmVJZF0oKTsKICAgICAgY29uc3QgciA9IGF3YWl0IGFwaSgiL2FwaS9hZC12aWV3Iiwge25ldHdvcmt9KTsKICAgICAgaWYgKHIub2speyBzdGF0ZSA9IHIubWU7IHJlbmRlcigpOyB0b2FzdChyLm1lc3NhZ2UpOyB9CiAgICAgIGVsc2UgdG9hc3Qoci5lcnJvcik7CiAgICB9IGNhdGNoKGUpeyB0b2FzdCgi4KaF4KeN4Kav4Ka+4KahIOCmpuCnh+CmluCmviDgprjgpq7gp43gpqrgp4LgprDgp43gpqMg4Ka54Kav4Ka84Kao4Ka/LCDgpobgpqzgpr7gprAg4Kaa4KeH4Ka34KeN4Kaf4Ka+IOCmleCmsOCngeCmqCIpOyB9CiAgICByZXR1cm47CiAgfQogIGNvbnN0IG1vZGFsID0gZG9jdW1lbnQuZ2V0RWxlbWVudEJ5SWQoImFkTW9kYWwiKTsKICBkb2N1bWVudC5nZXRFbGVtZW50QnlJZCgiYWRNb2RhbFRpdGxlIikudGV4dENvbnRlbnQgPQogICAgbmV0d29ya1swXS50b1VwcGVyQ2FzZSgpK25ldHdvcmsuc2xpY2UoMSkgKyAiIOCmheCnjeCmr+CmvuCmoSDgpprgprLgppvgp4cuLi4iOwogIGRvY3VtZW50LmdldEVsZW1lbnRCeUlkKCJhZE1vZGFsVGV4dCIpLnRleHRDb250ZW50ID0gY2ZnLnpvbmVJZAogICAgPyAi4KaF4KeN4Kav4Ka+4Kah4Kaf4Ka/IOCmuOCmruCnjeCmquCnguCmsOCnjeCmoyDgpqbgp4fgppbgp4HgpqgiIDogIuCmoeCnh+CmruCniyDgpq7gp4vgpqEg4oCUIOCmheCnjeCmr+CmvuCmoSDgpqjgp4fgpp/gppPgpq/gprzgpr7gprDgp43gppXgp4fgprAgem9uZSBJRCDgpqzgprjgpr7gprLgp4cg4KaG4Ka44KayIOCmheCnjeCmr+CmvuCmoSDgpqbgp4fgppbgpr7gpqzgp4ciOwogIG1vZGFsLmNsYXNzTGlzdC5hZGQoInNob3ciKTsKICBsZXQgbGVmdCA9IDU7CiAgY29uc3QgYyA9IGRvY3VtZW50LmdldEVsZW1lbnRCeUlkKCJhZENvdW50Iik7CiAgYy50ZXh0Q29udGVudCA9IGxlZnQ7CiAgY29uc3QgaXYgPSBzZXRJbnRlcnZhbChhc3luYyAoKT0+ewogICAgbGVmdC0tOyBjLnRleHRDb250ZW50ID0gTWF0aC5tYXgobGVmdCwwKTsKICAgIGlmIChsZWZ0IDw9IDApewogICAgICBjbGVhckludGVydmFsKGl2KTsgbW9kYWwuY2xhc3NMaXN0LnJlbW92ZSgic2hvdyIpOwogICAgICBjb25zdCByID0gYXdhaXQgYXBpKCIvYXBpL2FkLXZpZXciLCB7bmV0d29ya30pOwogICAgICBpZiAoci5vayl7IHN0YXRlID0gci5tZTsgcmVuZGVyKCk7IHRvYXN0KHIubWVzc2FnZSk7IH0KICAgICAgZWxzZSB0b2FzdChyLmVycm9yKTsKICAgIH0KICB9LCAxMDAwKTsKfQpmdW5jdGlvbiBwaWNrTWV0aG9kKGVsKXsKICBkb2N1bWVudC5xdWVyeVNlbGVjdG9yQWxsKCIubWV0aG9kIikuZm9yRWFjaChtPT5tLmNsYXNzTGlzdC5yZW1vdmUoInNlbCIpKTsKICBlbC5jbGFzc0xpc3QuYWRkKCJzZWwiKTsgbWV0aG9kID0gZWwuZGF0YXNldC5tOwogIGRvY3VtZW50LmdldEVsZW1lbnRCeUlkKCJhY2NMYWJlbCIpLnRleHRDb250ZW50ID0KICAgIG1ldGhvZD09PSJiaW5hbmNlIiA/ICJCaW5hbmNlIFVTRFQg4KaF4KeN4Kav4Ka+4Kah4KeN4Kaw4KeH4Ka4IChCRVAyMCkiIDogKG1ldGhvZD09PSJia2FzaCIgPyAiYkthc2gg4Kao4Kau4KeN4Kas4KawIiA6ICJOYWdhZCDgpqjgpq7gp43gpqzgprAiKTsKICBkb2N1bWVudC5nZXRFbGVtZW50QnlJZCgiYWNjSW5wdXQiKS5wbGFjZWhvbGRlciA9IG1ldGhvZD09PSJiaW5hbmNlIiA/ICIweC4uLiIgOiAiMDFYWFhYWFhYWFgiOwp9CmZ1bmN0aW9uIHNldEFtdChuKXsgZG9jdW1lbnQuZ2V0RWxlbWVudEJ5SWQoImFtdElucHV0IikudmFsdWUgPSBuOyB9CmFzeW5jIGZ1bmN0aW9uIHdpdGhkcmF3KCl7CiAgY29uc3QgYWNjb3VudCA9IGRvY3VtZW50LmdldEVsZW1lbnRCeUlkKCJhY2NJbnB1dCIpLnZhbHVlLnRyaW0oKTsKICBjb25zdCBhbW91bnQgPSBwYXJzZUZsb2F0KGRvY3VtZW50LmdldEVsZW1lbnRCeUlkKCJhbXRJbnB1dCIpLnZhbHVlIHx8IDApOwogIGlmICghYWNjb3VudCkgcmV0dXJuIHRvYXN0KCLgpqjgpq7gp43gpqzgprAv4KaF4KeN4Kav4Ka+4Kah4KeN4Kaw4KeH4Ka4IOCmpuCmv+CmqCIpOwogIGlmICghYW1vdW50KSByZXR1cm4gdG9hc3QoIuCmquCmsOCmv+CmruCmvuCmoyDgprLgpr/gppbgp4HgpqgiKTsKICBjb25zdCByID0gYXdhaXQgYXBpKCIvYXBpL3dpdGhkcmF3Iiwge21ldGhvZCwgYWNjb3VudCwgYW1vdW50fSk7CiAgaWYgKHIub2speyBzdGF0ZSA9IHIubWU7IHJlbmRlcigpOyB9CiAgdG9hc3Qoci5vayA/IHIubWVzc2FnZSA6IHIuZXJyb3IpOwp9CmZ1bmN0aW9uIGNvcHlSZWYoKXsKICBjb25zdCBsaW5rID0gImh0dHBzOi8vdC5tZS8iICsgQk9UX1VTRVJOQU1FICsgIj9zdGFydGFwcD1yZWZfIiArIG1lLnVpZDsKICBpZiAobmF2aWdhdG9yLmNsaXBib2FyZCkgbmF2aWdhdG9yLmNsaXBib2FyZC53cml0ZVRleHQobGluayk7CiAgdG9hc3QoIuCmsOCnh+Cmq+CmvuCmsCDgprLgpr/gpoLgppUg4KaV4Kaq4Ka/IOCmueCmr+CmvOCnh+Cmm+CnhzogIiArIGxpbmspOwp9Cihhc3luYyBmdW5jdGlvbiBpbml0KCl7CiAgY29uc3QgciA9IGF3YWl0IGFwaSgiL2FwaS9yZWdpc3RlciIsIHtyZWZlcnJlcjogcmVmZXJyZXJJZCgpfSk7CiAgaWYgKHIub2speyBzdGF0ZSA9IHIubWU7IHJlbmRlcigpOyB9CiAgbG9hZFRhc2tzKCk7Cn0pKCk7Cjwvc2NyaXB0Pgo8L2JvZHk+CjwvaHRtbD4K"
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

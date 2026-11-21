# Messung der Live-Rechenzeit (lokal)

Gemessen am 2026-11-21 mit `bdg_live.kern` und `bdg_live.faust` (kalter Zwischenspeicher je Lauf), Python 3.14.6 aus dem Laufzeit-venv (`_venvs/runtime`), ein Prozess, Windows 11.
Last des Rechners (Prozessorauslastung laut Windows) vor und nach der Messung: 15 %. Auf Streamlit Cloud ist die Zeit **nicht gemessen**.

| Kunden n | Paket | Läufe | Wanduhr im Mittel | kleinster / größter Wert |
|---|---|---|---|---|
| 20 | Kern (Suche mit beiden Kapazitäten, Haupt-Lösung, Reparatur roh und mit lokaler Suche) | 6 | 1,9 s | 1,8 s / 2,0 s |
| 20 | Faustregeln (zwei Suchen mit einer Lastgröße, Reparatur der Summen-Lösung) | 6 | 1,8 s | 1,7 s / 2,0 s |
| 40 | Kern | 6 | 4,5 s | 4,1 s / 5,3 s |
| 40 | Faustregeln | 6 | 4,7 s | 4,2 s / 5,6 s |

Konfigurationen (je zwei Läufe): 20 Kunden: (k = 3, unabhängig, β = 1,15, Depot Mitte), (k = 5, gegenläufig, β = 1,00, Reserve 5 %, Depot Rand), (k = 3, gleichlaufend, β = 2,00, Mengenverteilung weit);
40 Kunden: (k = 3, unabhängig, β = 1,30), (k = 5, gegenläufig, β = 1,00, Reserve 5 %, Depot Rand, Mengenverteilung schief), (k = 3, gleichlaufend, β = 1,25). Zufalls-Seeds 901 bis 903 und 911 bis 913.

Folge für den Live-Umfang: beide Größen (20 und 40 Kunden) rechnen den Kern live (Spinner mit Zeitangabe), die Faustregeln nur auf Knopfdruck; die fünf Presets sind gespeichert und erscheinen sofort mit allen sieben Lösungen.
Die Zeiten in der App sind als „lokal gemessen“ gekennzeichnet und keine Zusage für Streamlit Cloud (dort nach dem Deploy messen).

Weitere Zeitangaben (zweite Messreihe, Punkt d, Rechner teils unter fremder Last): Live-Paket bei 40 Kunden Prozesszeit im Mittel 5,16 s (höchstens 5,86 s), Wanduhr im Mittel 5,72 s (höchstens 6,6 s); bei 20 Kunden Prozesszeit im Mittel 2,12 s.

# Hakola Pelivihko (`v0.6.0`)

Tumma-teemainen match-3-pulmapeli, joka on toteutettu Pythonilla ja `tkinter`-kirjastolla (valinnaisella `Pillow`-tuella aloituskuvalle).

## Ominaisuudet

* **Vaihtelevat pelitilat ja ruudukkokoot:** Parittomat tasot ovat siirtotasoja ja parilliset aikatasoja. Ruudukko kasvaa tasojen edetessä (`6×6` -> `9×9`), ja tavoitepisteet nousevat jatkuvasti tasolta toiselle kertyneiden pisteiden rinnalla.
* **Erikoispalat ja yhdistelmäräjäytykset:**
  * 4 palan rivi/sarake luo vaaka- tai pystysuuntaisen erikoispalan.
  * Risteävät osumat luovat pommin (`3×3`-alue), ja 5 palan linja luo kaiken tuhoavan erikoispalan.
  * Erikoispalojen yhdistäminen laukaisee suuremmat yhdistelmä- ja ruuturäjäytykset.
* **Tason mekaanikat ja bonukset:** Tiimalasista lisäaikaa (`+5s`) aikatasoilla, kompassista lisäsiirtoja (`+1`) siirtotasoilla sekä myöhemmillä tasoilla vahvistettuja ruutuja, kivipaloja, kruunu-symboli ja noppia.
* **Paikallinen tuloslista:** Tallentaa viimeisimmät `5` pelitulosta tiedostoon `hakola_pelivihko_tulokset.json` (saman kansion juureen tai `.exe`-tiedoston viereen).
* **Ohjaus:** Siirrä paloja vetämällä hiirellä tai klikkaamalla vierekkäisiä ruutuja. Aloitusnäytössä toimivat myös `Enter` ja `Väli`, ja pelin aikana `R` käynnistää tason tai uuden pelin.

## Käyttö

```bash
python match3_sketch.py
```

Jos haluat näyttää aloituskuvan, asenna `Pillow` (`pip install pillow`) ja aseta `latauskuva.jpg` sovelluksen resurssikansioon tai suoritettavan tiedoston viereen.

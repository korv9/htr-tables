# Impact-Aware Human Review for Historical Document Recognition: From Character Errors to Research Data Quality

Rapport på svenska, 2026-12-24. Allt är `exploratory`: utvärderingsmaterialet var känt sedan tidigare sprintar. Siffror och intervall (95 %, över källgrupper) finns i [resultaten](results.md).

## Sammanfattning

Vi frågade om historiska forskningsdata blir säkrare om människor först granskar de fel som betyder mest. Materialet är 3 868 datum ur finska flyttningslängder, lästa av en helt automatisk kedja, och 743 svenska datumrutor.

1. **En enkel regel gör nästan hela jobbet:** granska först poster utan användbart värde. Upp till 20 % granskning är den lika bra som facit. Vår metod med betydelse och geometri hittar 25.3 % av felen vid 10 % granskning mot 21.9 % för ren konfidens, men regeln hittar exakt lika många.
2. **För tysta fel**, där ett värde levererats, hjälper betydelse och geometri lite: 40.4 % mot 32.6 % vid 20 % granskning (+7.9 [1.6, 14.7]). Vid 10 % är skillnaden osäker.
3. **Semantisk entropi fungerade inte.** Sannolikheten för just det levererade värdet fungerar bättre.
4. **Är målet en totalsiffra, och felen många, är slumpurval med statistisk korrigering bäst:** 2–3 % fel mot 13 % för riktad rättning av höstflyttningarna.
5. **13 av 126 sidor står för 80 % av posterna i fel kolumn**, men de är svåra att hitta automatiskt.

Kostnad: 0 USD. Ingen GPU, inget Modal.

![Funna fel per budget](../../figures/impact_budget.png)

## De tjugo frågorna

**1. Vilken tidigare forskning ligger närmast?** Pedersen m.fl. (2024) granskade de 3 % minst säkra yrkeskoderna i norska folkräkningen 1950. Sintos m.fl. (2019) och ActiveClean (2016) väljer data att rätta efter effekten på svaret. Zrnic och Candès (2024) fördelar granskning för säkra skattningar. Kuhn m.fl. (2023) mäter osäkerhet över betydelser. [Matris](literature.md).

**2. Vilket gap är försvarbart?** I våra sökningar fann vi ingen studie som på *samma verkliga* registerfel jämför konfidens, betydelse, geometri och effekten på en forskningsfråga. Sökningarna var begränsade, och ingen artikel lästes i sin helhet.

**3. Vad är vårt möjliga bidrag?** Inte en ny metod. En jämförelse på verkliga fel där layout och läsning brister samtidigt, med ett tydligt negativt resultat: när saknade värden hanteras med en regel återstår lite för smartare ordningar.

**4. Hur väl förutsäger CER semantiska fel?** Delvis. 32 % av de finska rutorna med fel tecken ger ändå rätt år eller månad. Mellan församlingar följs CER och fel värden åt (rangkorrelation 0.82), men sämre när fel plats räknas med (0.59). 279 poster har perfekt text på fel plats, vilket CER inte kan se.

**5. Hur väl fungerar konfidens?** Måttligt: AUROC 0.72 för alla fel, 0.65 för tysta. Den är hög även för tomma svar och för rätt text på fel plats. Vid konfidens minst 0.95 är 564 av 2 199 poster fel.

**6. Kan semantisk entropi förbättra urvalet?** Inte i den form vi testade. Om alla alternativ är oanvändbara blir entropin noll och den sämsta rutan ser säkrast ut. Andelen läsare som ger samma *värde* fungerar, men mest tack vare regeln om saknade värden.

**7. Hur mycket hjälper geometri?** Den säkraste femtedelen av levererade värden har 3.7 % fel med betydelse och geometri, mot 11.2 % med konfidens (analys i efterhand). I antal funna fel vid 10 % är tillskottet inte statistiskt säkert.

**8. Vilken metod hittar flest viktiga fel?** Regeln, betydelse och betydelse med geometri delar förstaplatsen upp till 20 %. För tysta fel har betydelse med geometri högst punktvärde vid 10 och 20 %. En inlärd modell var inte bättre.

**9. Vad händer vid 1, 5, 10 och 20 %?** Andel funna fel i det finska materialet:

| Granskat | Slump | Konfidens | Regel, och vår metod | Facit |
|---|---|---|---|---|
| 1 % | 1.0 | 2.5 | 2.5 | 2.5 |
| 5 % | 5.0 | 12.2 | 12.6 | 12.6 |
| 10 % | 10.0 | 21.9 | 25.3 | 25.3 |
| 20 % | 20.0 | 37.9 | 50.6 | 50.6 |

**10. Hur förändras statistiska forskningsresultat?** Felen är mest luckor. Av 1 084 höstflyttningar hittas 661 utan granskning, 774 efter 10 % granskning och 826 om granskningen riktas mot frågan. Riktad granskning kan skada andra frågor: riktas den mot födda på 1870-talet hamnar medelfödelseåret 2.3 år fel i stället för 0.35.

![Tio forskningsfrågor](../../figures/impact_statistics.png)

**11. Kan gemensamma felorsaker identifieras?** De finns, men vi hittar dem dåligt. De 20 mest avvikande sidorna ger 130 rättade poster netto, slumpen 70 och facit 403. Att rätta en sidas kolumner lönar sig för datum bara om det kostar högst 4–7 rutors arbete. Det kan också förstöra: 611 poster lagas och 170 går sönder om alla sidor rättas.

**12. Hur påverkar HTR-fel yrkesklassning?** Lite, så länge läsaren är bra. Svaret kommer från det andra forskningsprogrammet (post 0047, commit `0b87c83`), inte från oss. På 1 432 svenska strejker, kodade av forskare, ger OccCANINE rätt HISCO-kod för 79.7 % av de korrekta texterna. Med 10 % simulerade teckenfel förloras 3.3 procentenheter, med 20 % 15.7. Av 302 verkligt lästa yrken får 98.3 % samma kod som den korrekta texten; det mäter stabilitet, inte riktighet. Farligast är rena men felaktiga ord, som `rector` läst som *actor*. Ingen har prövat om vår granskningsordning hittar dem.

**13. Vilka resultat är statistiskt pålitliga?** Att regeln och vår metod slår ren konfidens i det finska materialet; att vår metod slår konfidens för tysta fel vid 20 %; att riktad granskning mot en fråga hjälper vid 5 %. Osäkert: allt som bygger på de 42 svenska felen, geometrins eget bidrag och nyttan av sidrättning.

**14. Vilka begränsningar finns?** Bara datum. Utvalda sidor, ingen population. Facit innehåller fel. Kända data. Huvudmåttet var dåligt valt: 24 % av posterna avslöjar själva sitt fel, så metoderna kunde inte skiljas åt. Det syntes redan i utvecklingsdata, och jag borde ha sett det innan måttet frystes. 26 av de 42 svenska felen ligger i rutor med kvalitetsflagga, ofta felskurna.

**15. Hur kan en arkivarie använda detta?** Ta först poster utan värde. Granska sedan där läsarna ger olika år eller månad, eller där platsen är tveksam. Lägg alltid undan ett litet slumpurval, för bara det säger hur många fel som är kvar. [Demon](demo.html) visar arbetssättet med svenska rutor; ladda ner mappen `docs` för att köra den.

**16. Hur passar det i HTRflow och Workbench?** Workbench kan redan ordna kön efter en poängkolumn. Skriv `1 − risk` där, så behövs ingen ändring. I HTRflow hör steget hemma efter körningen, eftersom det behöver hela volymen och flera läsare. Ingen på Riksarkivet har tillfrågats.

**17. Hur kan det användas i Riksarkivets MCP?** Som fem läsande verktyg som hämtar ur en färdig kö, med `verified: false` på allt som ingen människa sett. Bara [designat](integration.md), inte byggt.

**18. Räcker det till en mindre artikel?** Till ett workshopbidrag kan det räcka, med det negativa resultatet i centrum. Det kräver bekräftelse på orört material, fler fält och en genomläsning av de närmaste artiklarna. I dag: nej.

**19. Vad krävs för ett produktionsförsök?** Ett svenskt register med facit för både layout och text, mätt granskningstid, minst två granskare med uppmätt samstämmighet, och ett slumpurval i varje volym.

**20. Vilket experiment bör göras härnäst?** Ett blint försök på ett svenskt register: regeln först, sedan hälften slump och hälften betydelse med geometri, med tidtagning. Huvudmått: tysta fel per granskad timme. Det avgör både kostnaden för en sida och om skillnaden på 8 punkter håller.

## Negativa resultat

- Semantisk entropi var sämre än textentropi i det finska materialet.
- Betydelse och geometri tillför inget över regeln, räknat på alla fel.
- En inlärd modell gav ingen synlig vinst.
- Riktad granskning uppfyllde inte sin regel vid 10 %.
- Sidrättning slog inte rutgranskning vid rimlig kostnad.
- Statistisk korrigering vann i 3 av 7 frågor, inte i de flesta.

## Exempel

![Svenska rutor](../../figures/impact_examples.png)

Rutorna är valda med regel, inte för hand. Flera "säkra men fel" har fel etikett: rutan visar `1832 7/10`, etiketten säger 23-10-56.

## Mer

[Protokoll](protocol-IR-1.md) · [Resultat, avvikelser och kommandon](results.md) · [Datainventering](audit.md) · [Litteratur](literature.md) · [Integration](integration.md) · [Sprintpost och plan för sammanslagning](../../sprints/impact/1.0-impact-aware-review.md)

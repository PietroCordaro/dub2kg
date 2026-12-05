# Costruzione e valutazione di Knowledge Graph da testo libero mediante LLM

Materiale sperimentale della tesi triennale in Informatica, Università di Bologna (2026).

La ricerca studia come la canonicalizzazione di entità e relazioni modifichi un knowledge graph estratto da testo libero con una pipeline ispirata a SocraticKG. Il corpus riguarda la musica dub e la sua storia. L'obiettivo è distinguere l'integrazione strutturale del grafo dalla conservazione del contenuto e dai limiti del verificatore automatico.

Il repository distribuisce risultati tabellari, metadati del corpus, figure e strumenti di verifica offline. **Non è un pacchetto per rieseguire l'estrazione con LLM e non distribuisce il knowledge graph granulare.**

## Avvio rapido

Per leggere i CSV e verificarne la coerenza basta Python 3 (testato con Python 3.13.5). Non servono GPU, chiavi API o connessione di rete. Dalla radice del repository:

```sh
sha256sum -c SHA256SUMS
python3 src/verify.py
```

Il primo comando controlla l'integrità dei file; il secondo verifica somme, denominatori, formule e concordanza fra tabelle. L'AUROC, le equivalenze semantiche e gli effetti delle fusioni non sono ricalcolabili dai soli aggregati.

Per rigenerare le quattro figure SVG, installare Matplotlib nell'ambiente Python e avviare il generatore:

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python src/figures.py --output figures
```

Il generatore è stato provato con Matplotlib 3.10.8 e NumPy 2.3.5 già installati; l'installazione da rete in un ambiente vuoto non è stata collaudata. I due script in `src/` sono strumenti di consultazione e controllo realizzati dopo le campagne sperimentali, non il codice storico di inferenza.

## Esperimenti e risultati

### Estrazione e confronto delle condizioni

Sul corpus storico di 12 documenti e 39 segmenti, otto esecuzioni a configurazione fissa danno 3.276 confronti esatti concordanti nelle fasi QA, raw e final (E1). Il risultato non implica stabilità rispetto a variazioni del testo: E2 confronta due riformulazioni di 12 segmenti; E4 confronta la pipeline con QA e l'estrazione diretta sugli 11 segmenti appaiati. I riferimenti manuali sono parziali e il loro recupero è giudicato automaticamente.

![Riferimenti riconosciuti prima e dopo la canonicalizzazione](figures/extraction.svg)

Tabelle: [ripetibilità](results/repeatability.csv), [matching delle riformulazioni](results/paraphrase_matching.csv), [copertura delle riformulazioni](results/paraphrase_coverage.csv), [QA e Direct](results/qa_vs_direct.csv).

### Canonicalizzazione e conservazione

Il corpus full comprende 54 documenti, 135 segmenti e 4.126 occorrenze iniziali. Le politiche trasformano lo stesso inventario, non sono nuove estrazioni indipendenti. La quota di occorrenze conservate e giudicate positive da MiniCheck è calcolata sul denominatore iniziale.

| Vista | Positive / 4.126 | Componenti deboli (full) | Raggiungibilità (common20) |
|---|---:|---:|---:|
| Raw | 4.003 (97,02%) | 491 | 61,46% |
| Locale appaiata | 3.134 (75,96%) | 199 | 81,47% |
| Globale | 2.322 (56,28%) | 132 | 90,99% |
| Ibrida | 3.659 (88,68%) | 250 | 81,46% |

Le componenti sono contate sul corpus full conservato, mentre la raggiungibilità usa l'universo comune di 4.053 occorrenze. I due denominatori non sono intercambiabili. La politica ibrida è esplorativa, non una scelta confermata su un test indipendente.

![Connettività e supporto nelle venti politiche](figures/policies.svg)

Tabelle: [20 politiche](results/policies.csv), [metriche delle otto viste con ledger](results/graph_metrics.csv), [transizioni dei giudizi](results/support_transitions.csv), [correzioni d'identità](results/identity_repairs.csv), [COMBO adattato](results/combo.csv). Gli ID delle politiche rimandano alla tabella omonima della tesi; le loro definizioni sono in [metodo e dati](docs/metodo.md#politiche-di-canonicalizzazione).

### Supporto documentale e limiti del verificatore

MiniCheck misura il supporto di un claim rispetto a un contesto. I controlli interni E3 e i due campioni esterni (LLM-AggreFact e VitaminC) evidenziano errori di classificazione. Le revisioni umane e le prove di verbalizzazione sono diagnostiche, non rappresentative. Una predizione positiva non certifica l'equivalenza di due etichette; una predizione negativa non dimostra necessariamente un errore della tripla.

Tabelle: [controlli E3](results/controls.csv), [revisione umana](results/human_review.csv), [verbalizzazione](results/verbalization.csv), [validazione esterna](results/minicheck_external.csv), [coppie VitaminC](results/vitaminc_pairs.csv).

### Struttura del grafo

La raggiungibilità è misurata mantenendo fissi gli 8.106 estremi delle occorrenze common20. La rimozione degli archi che non hanno alcuna occorrenza positiva mostra quanto la connettività dipenda dalle decisioni del verificatore. Le separazioni congiunte dei gruppi consentono di osservare effetti che non emergono dalle separazioni individuali.

![Raggiungibilità prima e dopo il filtro MiniCheck](figures/positive_filter.svg)

![Distribuzione cumulativa del grado](figures/degree_distribution.svg)

Tabelle: [filtro positivo](results/positive_filter.csv), [ablazioni congiunte](results/joint_ablation.csv), [destinazioni delle componenti minori](results/component_fates.csv), [distribuzione del grado](results/degree_distribution.csv). La raggiungibilità delle venti politiche è in `results/policies.csv`.

## Organizzazione

```text
src/       Verifica delle tabelle e generazione delle figure
data/     Metadati e inventario descrittivo del corpus
results/  Risultati delle campagne, senza testi o score individuali
figures/  Quattro visualizzazioni derivate dalle tabelle
docs/     Metodo, definizioni, provenienza e condizioni d'uso
```

Per interpretare i campi dei CSV, le unità di analisi e le condizioni sperimentali, consultare [docs/metodo.md](docs/metodo.md).

## Limiti di riproducibilità

Otto politiche sono state riscontrate su un ledger di occorrenze archiviato; le altre dodici sono documentate mediante aggregati storici. Il ledger e la lista common20 non sono inclusi. `src/verify.py` dispone anche di un replay opzionale, verificato sui dati privati (vedi [metodo e dati](docs/metodo.md#replay-opzionale)). Il codice, i prompt e i testi della pipeline storica sono conservati separatamente, ma non distribuiti in questa versione: non è disponibile una replica end-to-end delle inferenze.

Le metriche esterne sono state calcolate a partire dagli score archiviati, ma questi non sono inclusi. COMBO usa un protocollo adattato, non lo scorer ufficiale certificato. I risultati sperimentali raccolti in questo repository si riferiscono alla versione definitiva della tesi. Le successive revisioni editoriali non hanno modificato i dati e i risultati sperimentali.

## Riferimenti e condizioni d'uso

- Hogan et al., *Knowledge Graphs*, 2021 — [arXiv](https://arxiv.org/abs/2003.02320).
- Zhang e Soh, *Extract, Define, Canonicalize*, EMNLP 2024 — [ACL Anthology](https://aclanthology.org/2024.emnlp-main.548/).
- Mo et al., *KGGen*, NeurIPS 2025 — [codice](https://github.com/stair-lab/kg-gen/).
- Choi et al., *SocraticKG*, Findings ACL 2026 — [ACL Anthology](https://aclanthology.org/2026.findings-acl.1951/).
- Jiang et al., *GenRES*, NAACL 2024 — [ACL Anthology](https://aclanthology.org/2024.naacl-long.155/).
- Tang, Laban e Durrett, *MiniCheck*, EMNLP 2024 — [ACL Anthology](https://aclanthology.org/2024.emnlp-main.499/).
- Jiang et al., *COMBO*, EACL 2023 — [ACL Anthology](https://aclanthology.org/2023.eacl-main.26/).
- Schuster, Fisch e Barzilay, *Get Your Vitamin C!*, NAACL 2021 — [ACL Anthology](https://aclanthology.org/2021.naacl-main.52/).

Non sono inclusi articoli, pesi di modelli o dataset testuali di terzi. La licenza dei contributi propri deve essere definita dal titolare prima della distribuzione pubblica; il pacchetto non concede implicitamente una licenza. Le condizioni delle fonti esterne sono distinte in [docs/metodo.md](docs/metodo.md#fonti-e-diritti).

# Metodo e dati

## Corpus e configurazioni

I testi provengono da Wikipedia in inglese. La pipeline storica individua revisioni mediante MediaWiki, estrae la prosa principale e la divide in segmenti. Il corpus storico E1 comprende 12 documenti, 39 segmenti non sovrapposti (massimo 2.400 caratteri), 73.951 caratteri e 12.098 parole, calcolate con `str.split()`. Il corpus full comprende 54 documenti, 135 segmenti, 249.815 caratteri e 40.824 parole secondo l'inventario storico. Sei dei dodici documenti comuni hanno hash differenti; i due corpus non sono intercambiabili.

`data/corpus_documents.csv` conserva gli ID e i titoli del full, le dimensioni, il numero di occorrenze raw e di segmenti che hanno prodotto triple. Non contiene testo, URL di revisione o identificativi dei singoli fatti. `data/corpus_scopes.csv` distingue le misure sui testi E1 verificati privatamente dalle dimensioni storiche full. `data/corpus_areas.csv` riporta l'assegnazione tematica aggregata storica (non ricalcolata documento per documento).

E1 usa Qwen2.5-7B-Instruct, inferenza locale FP16, decoding greedy, seed 42 e budget di generazione di 900 token (QA), 400 (triple) e 250 (risoluzione). La pipeline storica produce QA 5W1H, triple atomiche e triple canonicalizzate per unità. Il modello registrato nel worker non va confuso con il default del client API. La versione esatta di tutti i pesi e delle librerie non è accertata per ogni campagna. Nel full, 109 segmenti completati, 18 recuperati e 8 utilizzati parzialmente producono rispettivamente, per le prime due classi insieme, 3.877 occorrenze, e per l'ultima 249. Non tutte le QA originarie sono disponibili.

Il verificatore è `lytang/MiniCheck-Flan-T5-Large`, revisione `96eafd01cee2d16cf81aaa2fb226b14f422a37b3`, soglia stretta `score > 0.5`. Il supporto rispetto al testo, il recupero dei fatti da blocchi di triple e l'equivalenza bidirezionale fra triple sono tre compiti distinti; non si trasferiscono automaticamente le prestazioni dall'uno all'altro.

`data/provenance.csv` identifica, per ogni tabella, i file sorgente e gli SHA-256 registrati al momento della selezione, oltre alle trasformazioni. I nomi delle fonti indicano artefatti esterni conservati privatamente, non percorsi locali. Per le copie rinominate, l'hash è quello della tabella consolidata; le fonti granulari e la genealogia completa sono nell'archivio privato.

## Estrazione e confronto

| File in `results/` | Unità e campi |
|---|---|
| `repeatability.csv` | E1: documento, segmento, fase, 8 ripetizioni, 28 coppie per segmento/fase, numero di confronti uguali e Jaccard medio. Le coppie non sono indipendenti. I record originali e i fingerprint sono stati confrontati privatamente; i conteggi sono aggregati. |
| `paraphrase_matching.csv` | E2: 12 segmenti × 2 fasi × 2 varianti. `baseline_n` e `variant_n` contano triple distinte; `matches` è il matching semantico massimo archiviato, `exact` gli abbinamenti esatti. `candidates` e `untested` sono coppie candidate/non testate. `J_sem=m/(a+b-m)`, `J_exact=e/(a+b-e)`, `F1_sem=2m/(a+b)`. Macro: media semplice sui segmenti. Non è stato rieseguito il giudizio delle coppie o il matching globale. |
| `paraphrase_coverage.csv` | E2: condizione e fase, 163 riferimenti manuali, positivi automatici. Un riferimento è riconosciuto se almeno un blocco riceve score >0,5. Blocchi di massimo 500 parole e 2.048 token per input completo. |
| `qa_vs_direct.csv` | E4: 11 segmenti di 10 documenti completati da entrambe le procedure, 148 riferimenti comuni; conteggi raw e final dei fatti riconosciuti, triple raw distinte per segmento e sommate, token d'ingresso e generazione per estrazione e risoluzione, chiamate registrate. Esclusi tentativo Direct malformato, valutazione, preprocessing e attesa in coda. Non misura tempo o costo monetario. |

Fonti storiche: archivi E1 ed E2/E4, proiezioni di matching e transizioni E2, tabella dei costi QA/Direct e rapporto E4 consolidato. Le proiezioni E1–E4 sono state riscontrate sugli originali conservati privatamente; i costi e le triple raw E4 provengono dagli aggregati storici. La copertura non rappresenta una misura esaustiva di recall rispetto a tutti i fatti del testo.

## Politiche di canonicalizzazione

Gli identificativi corrispondono alla tabella CP04 (non all'ordine di esecuzione). Una guardia sospende un gruppo proposto, mantenendone le forme grezze; non certifica che il gruppo sia errato. La scelta per frequenza conta gli ID distinti in cui compare l'etichetta e risolve i pari merito in ordine lessicografico.

| ID | Identificativo | Trasformazione |
|---:|---|---|
| 01 | `raw` | Triple grezze. |
| 02 | `matched_local` | Canonicalizzazione per segmento appaiata alle occorrenze raw. |
| 03 | `global` | Mappa globale di entità e predicati, rappresentanti LLM. |
| 04 | `entity_only` | Solo entità globali. |
| 05 | `predicate_only` | Solo predicati globali. |
| 06 | `freq_entity_only` | Frequenza per entità, predicati globali. |
| 07 | `freq_all` | Frequenza per entrambi, gruppi globali fissi. |
| 08 | `cluster_hub10_frequency` | Guardia Hub10, rappresentanti frequenti. |
| 09 | `cluster_combined_frequency` | Guardia combinata, rappresentanti frequenti. |
| 10 | `hub_5` | Per occorrenza: globale se conservata e massima esposizione degli estremi sostituiti <5; altrimenti raw. |
| 11 | `numeric_frequency` | Frequenza e protezione per firme numeriche divergenti. |
| 12 | `numeric_modal_frequency` | Come 11, con controllo di negazione/modalità nei predicati. |
| 13 | `freq_entities_raw_predicates` | Frequenza per entità, predicati grezzi. |
| 14 | `joint_exposure` | Rollback congiunto di 24 gruppi globali selezionati per esposizione. |
| 15 | `joint_observed_loss` | Rollback congiunto di 24 gruppi selezionati per transizioni negative osservate (diagnostica post hoc). |
| 16 | `hub10_global_rep` | Guardia Hub10, rappresentanti LLM. |
| 17 | `combined_global_rep` | Guardia combinata, rappresentanti LLM. |
| 18 | `lex_global_rep` | Guardia lessicale, rappresentanti LLM. |
| 19 | `lex_frequency` | Guardia lessicale, rappresentanti frequenti. |
| 20 | `combined_freq_raw_pred` | Guardia combinata sulle entità, rappresentanti frequenti, predicati grezzi (ibrida esplorativa). |

Hub10 sospende i gruppi di entità esposti ad almeno 10 occorrenze. La guardia lessicale interviene su firme numeriche divergenti, variazioni nella presenza di congiunzioni per le entità e sostituzioni di alias nuovo con target già esistente. La combinata è l'unione dei criteri Hub10 e lessicale. Le firme numeriche di 11/12 non sono identiche a quelle della guardia lessicale. Le regole non sono un risolutore semantico indipendentemente validato.

## Metriche del grafo

La popolazione `full` contiene 4.126 ID iniziali; `common20` contiene i 4.053 ID dichiarati comuni alle venti politiche. L'appartenenza a common20 proviene dai flag archiviati: non è stata ricalcolata da venti ledger. Una tripla distinta è una tupla (soggetto, predicato, oggetto); occorrenze ripetute mantengono ID distinti. `N` è il denominatore iniziale, `P` il numero di occorrenze mantenute e positive. Le esclusioni non sono giudizi negativi. `WCC` conta le componenti debolmente connesse della proiezione non orientata; `LCC` è la cardinalità in nodi della maggiore componente.

Per la raggiungibilità si fissano 8.106 estremi distinguibili (due per occorrenza). Si contano le coppie non ordinate di estremi nella stessa componente, incluse quelle che coincidono nello stesso nodo. Se una componente contiene m estremi, contribuisce m(m−1)/2 coppie. Il denominatore è 32.849.565; per le sole coppie fra documenti diversi è 31.541.708. I valori sono coppie di estremi, non fatti nuovi.

| File in `results/` | Unità e campi |
|---|---|
| `policies.csv` | 20 politiche, supporto e WCC su full e common20; nodi e triple sul full; `reachable`, `cross_reachable` e relativi denominatori su common20. `LEDGER_RECOMPUTED` indica riscontro su proiezioni granulari, `HISTORICAL_AGGREGATE_CONCORDANCE` indica confronto fra tesi e tabelle storiche. |
| `graph_metrics.csv` | Otto politiche × due universi: occorrenze mantenute, triple distinte, nodi, WCC e LCC. Mantiene i conteggi più dettagliati, non presenti per tutte le 20 politiche. |
| `support_transitions.csv` | Otto politiche, quattro combinazioni della predizione raw e trasformata su common20. La predizione resta quella archiviata, non una nuova inferenza. |
| `joint_ablation.csv` | Tre viste canonicalizzate, separazione simultanea dei gruppi inerti o attivi. `n` conta i gruppi; `perdita` è il numero di coppie non più raggiungibili; `delta_pp` è la variazione negativa in punti percentuali; confronto con la somma delle perdite individuali. |
| `positive_filter.csv` | Quattro viste, prima/dopo filtro. Un arco è mantenuto se ha almeno un'occorrenza positiva; i nodi isolati restano nella popolazione. `R` è la raggiungibilità percentuale. |
| `component_fates.csv` | 477 componenti minori raw su common20; classi `both`, `global`, `hybrid`, `none` indicano confluenza nella componente maggiore delle viste globale e/o ibrida. Non contiene coordinate o numerazione dell'atlante. |
| `identity_repairs.csv` | Due viste, baseline (step 0) e tre assegnazioni cumulative documentate. `changed_occurrences` è rispetto alla baseline. Replay delle assegnazioni, non nuova adjudication. Le cinque occorrenze modificate per vista non sono rivalutate da MiniCheck. |
| `degree_distribution.csv` | Tre viste full; `grado` conta vicini distinti escluso sé stesso, `nodi` è la frequenza e `quota_grado_almeno_x` è la CCDF. Denominatori distinti per vista. |
| `combo.csv` | COMBO adattato, 13.328 triple e 26.656 menzioni h+t, task NPC-E_ht, proposer char TF-IDF complete-link a soglia 0,8. TP, FP e FN contano coppie unite in entrambe le partizioni, solo nella predetta o solo nel gold adattato. Precision=TP/(TP+FP), recall=TP/(TP+FN), F1=2TP/(2TP+FP+FN). Non equivale a una replica dello scorer ufficiale. |

Provenienza: ledger DUB E6 selective-v2 (otto viste), proiezioni di Analisi DUB, tabella delle 20 politiche e tabella di raggiungibilità della mini-campagna strutturale, registro delle tre correzioni, Atlas I3 per il grado; aggregati COMBO della validazione esterna. Sono conservati separatamente gli originali, gli hash e la relazione fra ogni file distribuito e la fonte. La release non contiene etichette, mappe, ID di occorrenze o testo sorgente. Per le dodici politiche senza ledger non si possono ricalcolare le componenti né i giudizi dai soli aggregati.

## Validazione del supporto

| File in `results/` | Unità e campi |
|---|---|
| `controls.csv` | E3, 72 controlli appaiati (36 positivi e 36 negativi), 12 segmenti. V1 valuta 24 record, V2 tutti i 72. Righe ALL e per classe gold: non sommare ALL alle classi. TP/TN/FP/FN sono conteggi sui valutati. Campione bilanciato per costruzione. |
| `human_review.csv` | Tabella CP04 di 60 occorrenze raw su 3.877 eleggibili: 40 automatiche positive, 20 negative, un revisore. Supporto non pieno accorpa parziale e insufficiente; gli indeterminati non sono convertiti in errori. Trascrizione della tabella, non riscontro sui giudizi individuali. |
| `verbalization.csv` | Tabella CP04: 35 attesi positivi e 8 attesi negativi per condizione; quattro enumerazioni, due contesti × due formulazioni, 172 valutazioni. Trascrizione della tabella, selezione mirata e non rappresentativa. |
| `minicheck_external.csv` | LLM-AggreFact: 1.066/1.100 valutati, 34 mancanti; VitaminC: 300/300. Accuracy, balanced accuracy e AUROC sui valutati; bounds di accuracy su tutti i selezionati assumendo i mancanti tutti errati/corretti. Revisioni del modello/dataset registrate nelle colonne. |
| `vitaminc_pairs.csv` | 150 coppie contrastive; 133 con ordinamento corretto dello score, 70 con entrambe le decisioni corrette. Strati real/synthetic, contrasto e ALL si sovrappongono: non sommare tutte le righe. |

Provenienza: E3 V1/V2 originali e proiezioni riconciliate, tabelle CP04 per revisione umana e verbalizzazione, score individuali esterni archiviati per le metriche e il confronto delle coppie. L'AUROC è stata ricalcolata privatamente, non può esserlo con i CSV qui distribuiti. VitaminC è binarizzato SUPPORTS vs REFUTES/NOT ENOUGH INFO; il campione LLM-AggreFact è bilanciato per strato, non rappresentativo della prevalenza naturale. I due benchmark non stimano direttamente l'accuratezza del giudice sul DUB.

## Riproduzione delle figure

Le quattro figure sono nuove visualizzazioni dei risultati archiviati, non copie delle figure originali della tesi. `src/figures.py` legge le tabelle indicate; non accede ad altri file o servizi.

| Figura | Dati e lettura |
|---|---|
| `extraction.svg` | `paraphrase_coverage.csv`, `qa_vs_direct.csv`; percentuali su 163 e 148 riferimenti distinti; numeri sulle barre = conteggi, non percentuali. |
| `policies.svg` | `policies.csv`; assi su common20. Cerchi = riscontro su ledger, quadrati = aggregati storici; etichette = ID della tabella. Punti molto vicini possono sovrapporsi. |
| `positive_filter.svg` | `positive_filter.csv`; popolazione fissa di estremi, mantenimento degli isolati. Numeri sulle barre = percentuali. |
| `degree_distribution.svg` | `degree_distribution.csv`; CCDF su scala log-log, k≥1; i nodi di grado zero sono nei CSV e nei denominatori ma non sull'asse logaritmico. |

## Replay opzionale

Oltre ai controlli pubblici, lo stesso verificatore può ricalcolare la topologia delle otto politiche partendo dal ledger storico e dalla tabella delle occorrenze contenente i flag common20. I due file sono esterni alla release e non sono scaricati automaticamente. Il comando è stato collaudato sui file originali disponibili alla curatela:

```sh
python3 src/verify.py --ledger /percorso/policy_ledger.jsonl \
  --common-flags /percorso/occorrenze_tre_viste.csv
```

Sostituire i due percorsi con quelli dei file effettivamente ottenuti. Il JSONL contiene `policy`, `raw_id`, `doc_id`, `drop`, `prediction`, `spo_label_hashes` (tre identificatori di etichetta); il CSV contiene `vista`, `id`, `comune20`. Non occorrono le etichette in chiaro. Il replay calcola nodi, componenti, triple distinte, positivi archiviati, raggiungibilità e filtro positivo; non ricostruisce le mappe di canonicalizzazione, non rivaluta i claim e non ripete gli esperimenti.

## Fonti e diritti

Consultazione delle condizioni pubbliche: 4 dicembre 2026. Non sono distribuiti i testi delle fonti o dei benchmark, score individuali esterni, pesi, né codice e prompt di terzi.

- Wikipedia: [termini Wikimedia](https://foundation.wikimedia.org/wiki/Policy:Terms_of_Use). Il testo ordinario è soggetto a CC BY-SA 4.0, con attribuzione e condizioni applicabili alle modifiche; esistono eccezioni. Non sono state accertate tutte le revisioni e attribuzioni del corpus. Si distribuiscono soltanto titoli e metadati descrittivi.
- LLM-AggreFact: [scheda dataset](https://huggingface.co/datasets/lytang/LLM-AggreFact) e [README](https://huggingface.co/datasets/lytang/LLM-AggreFact/blob/main/README.md). La scheda corrente indica CC BY-ND 4.0 e accesso condizionato all'accettazione. La scheda della revisione sperimentale non è risultata accessibile durante la consultazione. Nessun esempio del dataset è redistribuito.
- VitaminC: [condizioni dei dati](https://github.com/TalSchuster/VitaminC/blob/main/DATA_LICENSE). Le annotazioni incorporano Wikipedia e, per la parte sintetica, FEVER; si applicano le condizioni delle fonti, con CC BY-SA 3.0 quando le condizioni Wikipedia non sono disponibili. Non è stata verificata la scheda della revisione sperimentale su Hugging Face.
- COMBO: [repository ufficiale](https://github.com/jeffchy/COMBO), che dichiara Apache-2.0; non si estende automaticamente tale licenza alle fonti incorporate nel benchmark. Si distribuiscono quattro aggregati numerici del confronto adattato.
- SocraticKG: [repository ufficiale](https://github.com/LABA-SNU/SocraticKG), che dichiara MIT. L'esatta provenienza della copia storica e delle modifiche locali deve essere riconciliata con la licenza e gli avvisi applicabili prima di redistribuire il codice e i prompt.

Non è stata scelta una licenza per i contributi propri. Prima della distribuzione pubblica il titolare deve approvare la selezione, le attribuzioni e la licenza; le condizioni di terzi restano distinte. Gli aggregati non contengono i testi dei dataset, ma la loro pubblicabilità non è stata certificata legalmente.

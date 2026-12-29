Mapping Bollywood | Full corpus checks and 20 repeated draws

Use the manuscript's data and code snapshot df6a48741ba9de0031d8a11bb8f436ca88d64e5c.
Reproduce in a clean copy with Python 3.12 and the Python standard library.
From the project root run python Queries/build_integrated_graph.py
Then run python path/to/validate_paper.py . results
The script reads Dataset/integrated and the archived inputs. Use an empty results folder.

Graph.csv counts unique node IDs in the six entity tables. Each source assertion
was checked for existing subject and object IDs. A distinct edge is a unique
subject, predicate and object. An endpoint check measures internal integrity.

Films.csv covers 9,510 films. The 343 singletons have no merge to assess.
Film IDs are sorted before sampling. The 9,167 groups with multiple rows
include 12 with rows from a single file. Source records are numbered from 2
after the CSV header. Film source_trace checks crosswalk title and year against
each referenced input. A shared_id_path connects all rows by chains of matching
nonempty TMDB, IMDb, Wikidata or Filmapia identifiers or English Wikipedia
pages. Source files can share upstream records. same_title_year requires a
single normalized title and a single year present on all rows. Year differences
flag metadata conflicts. Director_check.csv includes groups with credits
in at least two files. For each file the script collects names, splitting
semicolon and vertical bar delimiters, then compares sets using NFKC, case
folding and word tokens. A common name must occur across all contributing
files. Directors were omitted from the identity rules. Spelling, missing credits,
joint credits and shared data origins limit this diagnostic.
Film_flags.csv includes any year conflict, incomplete shared identifier
connectivity or director disagreement where comparable. These flags can overlap.

Locations.csv contains accepted film-level assertions only. A film and place may
have several source rows. The two relations are filming and narrative (setting).
label_agrees checks the graph label against the source row's place labels
after the same text normalization. For directory entries the first part before
the address separator is used. A row can name several places. For the heritage
JSON the reference is an ID. source_trace adds the configured site alias table
and the heritage JSON IDs. Place_variants.csv lists the 269 rows left after
that step. source_reconciled checks film, relation and place using the available
input IDs, labels or documented directory mappings. For enriched records, film
IDs follow the crosswalk. The cache uses the Wikidata film key. For reviewed
heritage records the locator is the 1-based JSON index. These checks use the
stored data. A place ID can persist even when the original mapping was mistaken.
evidence_pattern checks Wikipedia category text for shot versus set and its
source label, or the Wikidata item, P915/P840 and source place ID in a stored
query statement. A blank means the rule did not apply. has_url measures the
presence of an HTTP(S) prefix on the claim, without testing site availability.
Location_breakdown.csv shows the relation totals. Song filming is separate.

Runs.csv has two groups of 20 rows. Each cell is a count within 200.
Summary.csv provides counts in the population, means, min, max, and sample
standard deviations of percentages in percentage points. The director_overlap
column counts films with a common director among all 200. To obtain conditional
agreement divide that count by director_comparable in the same run. The full
conditional director comparison is in Director_check.csv. Each group uses a
fresh Python random.Random(seed).sample on sorted IDs for each seed from
20261228 to 20261247 inclusive. Each row's run_draw lists run/position pairs.
The same record may occur in different runs. Ranges are observed minima and
maxima. Use the census counts for the fixed snapshot.

Song_counts.csv summarizes the 437 unique candidate row numbers in the supplied
decisions file. Song_decisions.csv is the repository review log. Evidence groups
may span several rows. The 52 accepted rows describe the candidate review.
The integrated graph also includes two earlier song links.

Manual_review contains the original first draws. Use a human reviewer to
compare the input identities with the same production, allowing for alternate
titles and releases. For locations check that the cited evidence supports the
film, relation and place at the stated scale. Distinguish filming from setting.
Record correct, incorrect or unresolved, reviewer and supporting reason. Retain
unresolved cases and report their count. For each sample, report correct /
(correct + incorrect) among adjudicated cases with coverage, and correct / 200
as a conservative lower bound. Repeated draws of unlabelled records do not
supply a human precision estimate. The previous song review is a separate task.

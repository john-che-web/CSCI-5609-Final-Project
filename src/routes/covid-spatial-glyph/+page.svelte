<script lang="ts">
 import MonthlySpatialGlyph from "#lib/flight-events/MonthlySpatialGlyph.svelte";
 import source from "../../../data-preprocess/processed_data/covid_spatial.json";
 const config={"title": "Fewer flights. Different airport experiences.", "eyebrow": "COVID-19 / 2019–2021", "description": "Compare 2019–2021 airport patterns: cancellation rate and mean arrival delay can move in different directions while flight volume contracts.", "question": "Which airports lost service, and did lower delay coincide with cancellations?", "defaultMonth": 16, "eventStart": 15, "eventEnd": 17, "original": "/covid"} as const;
</script>
<MonthlySpatialGlyph {source} {config}/>

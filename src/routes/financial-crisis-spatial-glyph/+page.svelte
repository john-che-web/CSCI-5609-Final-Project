<script lang="ts">
 import MonthlySpatialGlyph from "#lib/flight-events/MonthlySpatialGlyph.svelte";
 import source from "../../../data-preprocess/processed_data/financial_crisis_spatial.json";
 const config={"title": "Service can shrink without a cancellation spike.", "eyebrow": "FINANCIAL CRISIS / 2006–2010", "description": "Compare 2006–2010 airport records, cancellations and arrival delays around the financial crisis and Great Recession. Weather and airline restructuring overlap with this period; a cancellation hotspot is not automatically an effect of the crisis.", "question": "Did service contraction concentrate at particular airports, even without high cancellation rates?", "defaultMonth": 33, "eventStart": 24, "eventEnd": 42, "original": "/financial-crisis"} as const;
</script>
<MonthlySpatialGlyph {source} {config}/>

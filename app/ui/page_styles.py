PAGE_STYLES = """
<style>
:root {
  --vg-salt: #F3F6F4;
  --vg-shallows: #DCE7E3;
  --vg-deep: #12324A;
  --vg-kelp: #5E7670;
  --vg-marigold: #E9B21F;
  --vg-tide: #4F8A9B;
  --vg-seagrass: #1E6A50;
  --vg-signal: #A1243A;
  --vg-rope: #B9CBC5;
  --vg-line: rgba(18, 50, 74, 0.12);
  --vg-foam: rgba(243, 246, 244, 0.72);
  --vg-haze: rgba(243, 246, 244, 0.34);
}

[data-testid="stMainBlockContainer"] {
  padding-top: 2rem;
}
[data-testid="stButtonGroup"] button[data-selected]:not([data-disabled]) {
  border-color: var(--vg-deep);
  background: var(--vg-deep);
  color: var(--vg-salt);
}
[data-testid="stButtonGroup"] button[data-selected]:not([data-disabled]) p {
  color: inherit;
}
[data-testid="stWidgetLabel"] p {
  font-size: 0.875rem;
  font-weight: 600;
}
[data-testid="stBaseButton-primaryFormSubmit"] {
  min-height: 3rem;
  margin-top: 0.25rem;
}
[data-testid="stBaseButton-primaryFormSubmit"] p {
  font-size: 1rem;
  font-weight: 650;
}
[data-testid="stNumberInputStepUp"],
[data-testid="stNumberInputStepDown"],
[data-testid="InputInstructions"] {
  display: none;
}

.vg-masthead {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.5rem 1.25rem;
  padding-bottom: 1.25rem;
  border-bottom: 1px solid var(--vg-line);
  margin-bottom: 0.75rem;
}
.vg-brand {
  display: flex;
  align-items: center;
  gap: 0.6rem;
}
.vg-mark {
  width: 1.75rem;
  height: 1.75rem;
  flex: none;
  background: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E%3Crect width='64' height='64' rx='14' fill='%2312324A'/%3E%3Cpath d='M16.5 48.5Q18.5 20.5 45.5 18.5' fill='none' stroke='%23F3F6F4' stroke-width='4.8' stroke-linecap='round'/%3E%3Ccircle cx='16.5' cy='48.5' r='4.2' fill='%23F3F6F4'/%3E%3Ccircle cx='45.5' cy='18.5' r='11.5' fill='%2312324A'/%3E%3Ccircle cx='45.5' cy='18.5' r='8' fill='%23E9B21F'/%3E%3C/svg%3E")
    center / contain no-repeat;
}
.vg-wordmark {
  margin: 0;
  padding: 0;
  font-size: 1.375rem;
  font-weight: 720;
  font-stretch: 120%;
  line-height: 1;
  letter-spacing: 0.01em;
  color: var(--vg-deep);
}
.vg-tagline {
  margin: 0;
  padding-left: 1.25rem;
  border-left: 1px solid var(--vg-line);
  font-size: 0.95rem;
  line-height: 1.4;
  color: var(--vg-kelp);
}

.vg-hidden {
  position: absolute;
  width: 1px;
  height: 1px;
  overflow: hidden;
  clip-path: inset(50%);
  white-space: nowrap;
}

.vg-chart {
  box-sizing: border-box;
  padding: 2.5rem 2.75rem 2.75rem;
  border-radius: 1rem;
  background: var(--vg-deep) url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 800 560' preserveAspectRatio='xMaxYMin slice'%3E%3Cfilter id='w' x='-30%' y='-30%' width='160%' height='160%'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.0055' numOctaves='2' seed='11'/%3E%3CfeDisplacementMap in='SourceGraphic' scale='110'/%3E%3C/filter%3E%3Cg fill='none' stroke='%23F3F6F4' stroke-opacity='0.1' stroke-width='1.2' filter='url(%23w)'%3E%3Ccircle cx='690' cy='90' r='26'/%3E%3Ccircle cx='690' cy='90' r='60'/%3E%3Ccircle cx='690' cy='90' r='94'/%3E%3Ccircle cx='690' cy='90' r='128'/%3E%3Ccircle cx='690' cy='90' r='162'/%3E%3Ccircle cx='690' cy='90' r='196'/%3E%3Ccircle cx='690' cy='90' r='230'/%3E%3Ccircle cx='690' cy='90' r='264'/%3E%3Ccircle cx='690' cy='90' r='298'/%3E%3Ccircle cx='690' cy='90' r='332'/%3E%3Ccircle cx='690' cy='90' r='366'/%3E%3Ccircle cx='690' cy='90' r='400'/%3E%3Ccircle cx='690' cy='90' r='434'/%3E%3Ccircle cx='690' cy='90' r='468'/%3E%3Ccircle cx='90' cy='560' r='30'/%3E%3Ccircle cx='90' cy='560' r='64'/%3E%3Ccircle cx='90' cy='560' r='98'/%3E%3Ccircle cx='90' cy='560' r='132'/%3E%3Ccircle cx='90' cy='560' r='166'/%3E%3C/g%3E%3C/svg%3E")
    right top / cover no-repeat;
  color: var(--vg-salt);
}
.vg-chart .vg-destination {
  color: var(--vg-salt);
}

.vg-team.vg-chart {
  display: flex;
  flex-direction: column;
  min-height: 33.75rem;
}
.vg-team .vg-destination {
  font-size: clamp(2.5rem, 4.4vw, 4.25rem);
}
.vg-team-lead {
  max-width: 44ch;
  margin: 1.25rem 0 0;
  font-size: 1.1rem;
  line-height: 1.55;
  color: var(--vg-foam);
}
.vg-team ol.vg-stops {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 0 1.75rem;
  margin: auto 0 0;
  padding: 3rem 0 0;
  list-style: none;
}
.vg-stop {
  position: relative;
  display: flex;
  flex-direction: column;
  gap: 0.35rem;
  margin: 0;
  padding: 1.9rem 0 0;
}
.vg-stop::before {
  content: "";
  position: absolute;
  top: 0;
  left: 0;
  z-index: 1;
  box-sizing: border-box;
  width: 1rem;
  height: 1rem;
  border: 2px solid var(--vg-salt);
  border-radius: 50%;
  background: var(--vg-deep);
}
.vg-stop:not(:last-child)::after {
  content: "";
  position: absolute;
  top: calc(0.5rem - 1px);
  left: 1.45rem;
  right: -1.3rem;
  height: 2px;
  background: repeating-linear-gradient(
    90deg, var(--vg-haze) 0 0.5rem, transparent 0.5rem 0.85rem
  );
}
.vg-stop-name {
  font-weight: 700;
  font-stretch: 125%;
}
.vg-stop-detail {
  max-width: 28ch;
  font-size: 0.95rem;
  line-height: 1.5;
  color: var(--vg-foam);
}
.vg-stop-waiting::before {
  border-color: var(--vg-haze);
}
.vg-stop-waiting .vg-stop-name {
  color: var(--vg-foam);
}
.vg-stop-done::before {
  background: var(--vg-salt);
}
.vg-stop-done:not(:last-child)::after {
  background: repeating-linear-gradient(
    90deg, var(--vg-salt) 0 0.5rem, transparent 0.5rem 0.85rem
  );
}
.vg-stop-active::before {
  border-color: var(--vg-marigold);
  background: var(--vg-marigold);
  animation: vg-signal 1.6s ease-out infinite;
}
.vg-stop-active .vg-stop-detail {
  color: var(--vg-salt);
}
@keyframes vg-signal {
  from { box-shadow: 0 0 0 0 rgba(233, 178, 31, 0.6); }
  to { box-shadow: 0 0 0 0.7rem rgba(233, 178, 31, 0); }
}

.vg-destination {
  margin: 0;
  font-size: clamp(3rem, 7vw, 6rem);
  font-weight: 850;
  font-stretch: 150%;
  line-height: 0.95;
  overflow-wrap: anywhere;
  color: var(--vg-deep);
}
.vg-country {
  margin: 0.5rem 0 2.25rem;
  font-size: 1.15rem;
  color: var(--vg-kelp);
}

.vg-route {
  display: flex;
  align-items: center;
  gap: 0.75rem;
}
.vg-route-end {
  font-weight: 650;
  white-space: nowrap;
}
.vg-route-end:first-child::before,
.vg-route-end:last-child::after {
  content: "";
  display: inline-block;
  width: 0.7rem;
  height: 0.7rem;
  border-radius: 50%;
  background: var(--vg-marigold);
  vertical-align: middle;
}
.vg-route-end:first-child::before {
  margin-right: 0.5rem;
}
.vg-route-end:last-child::after {
  margin-left: 0.5rem;
}
.vg-route-line {
  flex: 1;
  height: 2px;
  background: repeating-linear-gradient(
    90deg, var(--vg-deep) 0 0.5rem, transparent 0.5rem 0.85rem
  );
  transform-origin: left center;
  animation: vg-draw-route 900ms ease-out both;
}
.vg-route-line + .vg-route-label + .vg-route-line {
  animation-delay: 450ms;
}
.vg-route-label {
  font-size: 0.9rem;
  color: var(--vg-kelp);
  white-space: nowrap;
}
.vg-route-note {
  margin: 0.5rem 0 2.25rem;
  font-size: 0.95rem;
  color: var(--vg-kelp);
}
.vg-pick .vg-chart {
  margin-bottom: 2.5rem;
}
.vg-chart .vg-country {
  color: var(--vg-foam);
}
.vg-chart .vg-route-end {
  color: var(--vg-salt);
}
.vg-chart .vg-route-line {
  background: repeating-linear-gradient(
    90deg, var(--vg-salt) 0 0.5rem, transparent 0.5rem 0.85rem
  );
}
.vg-chart .vg-route-label,
.vg-chart .vg-route-note {
  color: var(--vg-foam);
}
.vg-chart .vg-route-note {
  margin-bottom: 0;
}
@keyframes vg-draw-route {
  from { transform: scaleX(0); }
  to { transform: scaleX(1); }
}

.vg-budget-total {
  margin: 0 0 0.6rem;
  font-size: 1.1rem;
}
.vg-budget-total strong {
  font-weight: 750;
}
.vg-bar {
  position: relative;
  display: flex;
  height: 0.9rem;
  background: var(--vg-shallows);
}
.vg-bar-flight { background: var(--vg-deep); }
.vg-bar-hotel { background: var(--vg-tide); }
.vg-bar-food { background: var(--vg-marigold); }
.vg-bar-limit {
  position: absolute;
  top: -0.35rem;
  bottom: -0.35rem;
  width: 2px;
  background: var(--vg-deep);
  transform: translateX(-1px);
}
.vg-budget dl.vg-costs {
  display: flex;
  flex-wrap: wrap;
  gap: 0.75rem 2rem;
  margin: 0.9rem 0 0;
  padding: 0;
}
.vg-costs div {
  margin: 0;
  padding: 0;
}
.vg-costs dt {
  margin: 0;
  padding: 0;
}
.vg-costs dt {
  font-size: 0.85rem;
  color: var(--vg-kelp);
}
.vg-costs dd {
  margin: 0;
  font-weight: 650;
  font-variant-numeric: tabular-nums;
}
.vg-key {
  display: inline-block;
  width: 0.6rem;
  height: 0.6rem;
  margin-right: 0.4rem;
}
.vg-key-flight { background: var(--vg-deep); }
.vg-key-hotel { background: var(--vg-tide); }
.vg-key-food { background: var(--vg-marigold); }
.vg-verdict {
  margin: 1rem 0 2.25rem;
  font-weight: 650;
}
.vg-verdict-within { color: var(--vg-seagrass); }
.vg-verdict-over { color: var(--vg-signal); }

.vg-reason {
  max-width: 62ch;
  margin: 0 0 2rem;
  font-size: 1.1rem;
  line-height: 1.6;
}

.vg-restaurants h3,
.vg-others h3 {
  margin: 0 0 0.75rem;
  font-size: 1.05rem;
  font-weight: 700;
  font-stretch: 125%;
}
.vg-restaurants ul {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
  margin: 0;
  padding: 0;
  list-style: none;
}
.vg-restaurants li {
  padding: 0.35rem 0.75rem;
  border-radius: 0.375rem;
  background: var(--vg-shallows);
}

.vg-others {
  margin-top: 2.75rem;
  padding-top: 1.5rem;
  border-top: 2px solid var(--vg-shallows);
}
.vg-others ul {
  margin: 0;
  padding: 0;
  list-style: none;
}
.vg-others li {
  display: grid;
  grid-template-columns: 1fr auto 8rem;
  gap: 1.5rem;
  padding: 0.75rem 0;
  border-bottom: 1px solid var(--vg-shallows);
}
.vg-other-place { font-weight: 650; }
.vg-other-cost { font-variant-numeric: tabular-nums; }
.vg-other-fit {
  color: var(--vg-kelp);
  text-align: right;
}

@media (max-width: 640px) {
  .vg-tagline {
    flex-basis: 100%;
    padding-left: 0;
    border-left: none;
  }
  .vg-chart {
    padding: 1.75rem 1.5rem 2rem;
    border-radius: 0.75rem;
  }
  .vg-team.vg-chart {
    min-height: 0;
  }
  .vg-team ol.vg-stops {
    grid-template-columns: 1fr;
    gap: 1.5rem;
    padding-top: 2.25rem;
  }
  .vg-stop {
    padding: 0 0 0 2rem;
  }
  .vg-stop:not(:last-child)::after,
  .vg-stop-done:not(:last-child)::after {
    top: 1.45rem;
    bottom: -1.3rem;
    left: calc(0.5rem - 1px);
    right: auto;
    width: 2px;
    height: auto;
    background: repeating-linear-gradient(
      180deg, var(--vg-haze) 0 0.5rem, transparent 0.5rem 0.85rem
    );
  }
  .vg-stop-done:not(:last-child)::after {
    background: repeating-linear-gradient(
      180deg, var(--vg-salt) 0 0.5rem, transparent 0.5rem 0.85rem
    );
  }
  .vg-others li {
    grid-template-columns: 1fr;
    gap: 0.2rem;
  }
  .vg-other-fit { text-align: left; }
}

@media (prefers-reduced-motion: reduce) {
  .vg-route-line,
  .vg-stop-active::before { animation: none; }
}
</style>
"""

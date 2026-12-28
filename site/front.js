// The one thing to play with: the same bridge job at the planned amounts, then at the amounts Texas paid for.
const $ = (id) => document.getElementById(id), D = JSON.parse($("data").textContent), lanes = $("lanes").children;
let real = false;
function show() {
  const s = D[real ? "real" : "plan"], low = s.totals.indexOf(Math.min(...s.totals));
  [...lanes].forEach((lane, i) => {
    lane.style.setProperty("--y", i === low ? 0 : 1);
    lane.classList.toggle("took", real && i === low);
    lane.querySelector("span").textContent = "$" + s.totals[i].toLocaleString("en-US");
  });
  [...$("pads").children].forEach((pad, i) => pad.classList.toggle("off", i >= s.pads));
  $("told").textContent = s.told;
  $("go").textContent = real ? "Back to the plan" : "Use the real amounts";
}
$("go").onclick = () => { real = !real; show(); };

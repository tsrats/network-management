var myVar;

function pageSpinner() {
  myVar = setTimeout(showPage, 3000);
}

function showPage() {
  document.getElementById("loader").style.display = "none";
}

window.addEventListener("pageshow", (event) => {
  if (event.persisted) {
    document.getElementById('splash').style.display='none';
}});

function tableSearch() {
  // Declare variables
  var input, filter, table, tr, td, i, txtValue;
  input = document.getElementById("searchInput");
  filter = input.value.toUpperCase();
  table = document.getElementById("theTable");
  tr = table.getElementsByTagName("tr");

  // Loop through all table rows, and hide those who don't match the search query
  for (i = 0; i < tr.length; i++) {
    td = tr[i].getElementsByTagName("td");
    for (var j = 0; j < td.length; j++) {
      txtValue = td[j].textContent || td[j].innerText;
      if (txtValue.toUpperCase().indexOf(filter) > -1) {
        tr[i].style.display = "";
        break;
      } else {
        tr[i].style.display = "none";
      }
    }
  }
}


const el = document.getElementById('content');
let lastScale = 1;
let startDist = 0;
let startScale = 1;
  
function getDistance(touches){
  const [a,b] = touches;
  const dx = a.pageX - b.pageX;
  const dy = a.pageY - b.pageY;
  return Math.hypot(dx,dy);
}

el.addEventListener('touchstart', e=>{
  if(e.touches.length===2){
    startDist = getDistance(e.touches);
    startScale = lastScale;
    e.preventDefault();          // stop native zoom
  }
});

el.addEventListener('touchmove', e=>{
  if(e.touches.length===2){
    const dist = getDistance(e.touches);
    const scale = startScale * (dist / startDist);
    
    /* ---- clamp to a reasonable range ---- */
    const minScale = 0.5;   // allow zoom‑out to 50 %
    const maxScale = 3;     // allow zoom‑in to 300 %
    const clamped  = Math.min(Math.max(scale, minScale), maxScale);
    
    el.style.transform = `scale(${clamped})`;
    lastScale = clamped;
    e.preventDefault();
  }
});
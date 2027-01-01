"""Añade el modo de historias a la misma web. Las fechas antiguas siguen usando game.js."""


def install(folder):
    script = folder / "game.js"
    original = script.read_text(encoding="utf-8")
    if not all(
        mark in original
        for mark in (
            "function setPhase(",
            "elements.share.addEventListener",
            "try {\n  const response = await fetch",
        )
    ):
        raise RuntimeError("Comprueba la nueva versión de game.js antes de publicar")
    header = original.split("function setPhase(")[0]
    share = original[
        original.index("elements.share.addEventListener") : original.index(
            "try {\n  const response = await fetch"
        )
    ]
    script.write_text(header + share + STORY, encoding="utf-8")
    with (folder / "style.css").open("a", encoding="utf-8") as css:
        css.write("""
#play img { width:100%; max-height:52vh; object-fit:contain; border-radius:14px; display:block }
#play form { margin-top:14px; display:flex; gap:8px; flex-wrap:wrap }
#play input, #play button { padding:11px 14px; font:inherit; border-radius:12px; border:1px solid #8061b0; min-width:0 }
#play input {flex:1; background:#161028; color:white; width:8em; flex-basis:8em }
#play button {flex-grow:1; color:#221835; font-weight:700; background:var(--lime)}
#feedback {line-height:1.55}
h1 {font-size:clamp(28px,6.6vw,42px)}
""")


STORY = r"""
const normalize=s=>s.toString().normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLowerCase().replace(/\s|€/g,"").replace(/^0(?=\d:)/,"");
const scene=document.createElement("img");
let delayed, masking;
const mode=name=>{scene.src="./tablero-"+name+".webp"};
const examples={
  caja:"Tres cifras distintas. Los aciertos incluyen las cifras en su sitio. Puede empezar por 0.",
  cubo:"Monta el cubo con los números hacia fuera.",
  puertas:"En cada pareja, una sola frase es cierta.",
  espejo:"Usa el formato de 12 horas.",
  metro:"Usa el formato de 24 horas.",
  puente:"Todos empiezan en la misma orilla. Responde en minutos.",
  isla:"I es izquierda. D es derecha. Usa la orientación del barco.",
  ventana:"La imagen cambiará. Escribe la casilla de la nueva luz."
};
function equalAnswer(guess) {
 const given=normalize(guess), expected=normalize(challenge.solution);
 if(challenge.extreme && challenge.scene==="urna"){
    const fraction=/^(\d{1,7})\/(\d{1,7})$/.exec(given);
    if(!fraction || Number(fraction[2])===0) return false;
    const [a,b]=expected.split("/").map(Number);
    return Number(fraction[1])*b===Number(fraction[2])*a;
 }
 return given===expected;
}
function done(guess){
 if(phase!=="active") return;
 clearInterval(timer);phase="over";
 const age=(performance.now()-startTime)/1000;
 const correct=age<30 && guess!==null && equalAnswer(guess);
 elements.seconds.textContent=Math.max(0,30-Math.floor(age));
 const answer=challenge.solution;
 elements.feedback.textContent=(correct?"¡Lo pillaste! ":age>=30?"¡Tiempo! ":"Casi. ")+ "Respuesta · "+answer+". "+(challenge.explanation||"");
 elements.play.querySelector("form")?.remove();
 elements.start.textContent="Volver a jugar";elements.start.hidden=false;
 elements.share.hidden=false;
 result=correct?"¡Lo pillé en "+Math.ceil(age)+" s!":"¿Lo resolverías en 30 segundos?";
}
function begin(){
 mode("solve");
 phase="active";startTime=performance.now();
 const form=document.createElement("form");
 elements.play.append(form);
 const options=challenge.choices.length?challenge.choices:
 (["astro","cubo"].includes(challenge.scene)?["A","B","C","D"]:
 challenge.scene==="cine"?challenge.board.names:
 challenge.scene==="carrera"?challenge.board.rows.map(r=>r[0]):[]);
 if(options.length){
    for(const text of options){
        const b=document.createElement("button");b.type="button";b.textContent=text;
        b.onclick=()=>done(text);form.append(b);
    }
 }else{
    const entry=document.createElement("input");entry.required=true;entry.maxLength=20;
    entry.setAttribute("aria-label","Tu respuesta");entry.autocomplete="off";
    entry.placeholder=["metro","espejo"].includes(challenge.scene)?"hh:mm":challenge.scene==="caja"?"Clave":"Respuesta";
    if(challenge.extreme && challenge.scene==="fichas")entry.placeholder="Fila y cantidad, p. ej. B2";
    else if(challenge.extreme && challenge.scene==="urna")entry.placeholder="Fracción, p. ej. 2/5";
    else if(["caja","tinta","serie","puente","ruta","fichas","balanza","cafe"].includes(challenge.scene))entry.inputMode="numeric";
    const button=document.createElement("button");button.textContent="Comprobar";
    form.append(entry,button);
    form.onsubmit=event=>{event.preventDefault();if(entry.value.trim())done(entry.value)};
 }
 timer=setInterval(()=>{
    let left=30-Math.floor((performance.now()-startTime)/1000);
    elements.seconds.textContent=Math.max(0,left);
    if(left<=0)done(null);
 },100);
}
async function startStory(){
 clearInterval(timer);clearTimeout(delayed);clearTimeout(masking);
 elements.share.hidden=true;elements.start.hidden=true;
 elements.feedback.textContent="";elements.seconds.textContent=30;
 elements.play.replaceChildren(scene);
 mode(challenge.scene==="ventana"?"look":"solve");
 try{await scene.decode()}catch{elements.feedback.textContent="No se ha podido cargar el tablero.";elements.start.hidden=false;return}
 if(challenge.scene==="ventana"){
   masking=setTimeout(()=>mode("mask"),6000);delayed=setTimeout(begin,6600);
 }else begin();
}
const go=elements.start;
go.addEventListener("click",startStory);
try{
 const response=await fetch("./reto.json",{cache:"no-store"});
 if(!response.ok)throw Error();
 challenge=await response.json();
 elements.title.textContent=challenge.label;
 elements.edition.textContent=challenge.difficulty;
 elements.instruction.textContent=challenge.prompt+(challenge.extreme?"":" "+(examples[challenge.scene]||""));
 scene.alt=challenge.prompt;
 go.hidden=false;elements.watch.href=challenge.video;elements.watch.hidden=false;
 const pre=new Image();pre.src="./tablero-solve.webp";
}catch{elements.feedback.textContent="No se ha podido cargar el reto de hoy."}
"""

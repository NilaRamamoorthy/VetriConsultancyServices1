const toggle = document.getElementById("chatbot-toggle");
const box = document.getElementById("chatbot-box");

toggle.onclick = () => {

box.style.display =
box.style.display === "flex" ? "none" : "flex";

loadMessages();

};


document.getElementById("chatbot-send").onclick = sendMessage;


function loadMessages(){

fetch("/chatbot/messages/")

.then(r=>r.text())

.then(html => {

document.getElementById("chatbot-messages").innerHTML = html;

});

}


function sendMessage(){

let input = document.getElementById("chatbot-input");

fetch("/chatbot/send/", {

method: "POST",

headers: {

"Content-Type": "application/x-www-form-urlencoded",

"X-CSRFToken": getCookie("csrftoken")

},

body: "message=" + input.value

}).then(()=>{

input.value = "";

loadMessages();

});

}


function getCookie(name){

let cookieValue = null;

document.cookie.split(";").forEach(c => {

if (c.trim().startsWith(name))
cookieValue = c.split("=")[1];

});

return cookieValue;

}

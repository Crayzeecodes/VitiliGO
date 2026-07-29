const fs = require('fs');
const jsdom = require("jsdom");
const { JSDOM } = jsdom;

const html = fs.readFileSync('frontend/index.html', 'utf-8');
const dom = new JSDOM(html);
const document = dom.window.document;

console.log(document.getElementById('greeting-banner').className);

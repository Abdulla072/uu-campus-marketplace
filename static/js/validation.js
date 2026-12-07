function isValidPrice(value){return Number.isInteger(Number(value))&&Number(value)>=1&&Number(value)<=1000000;}
function isValidImage(file){return file&&file.size<=1000000&&["image/png","image/jpeg","image/webp"].includes(file.type);}

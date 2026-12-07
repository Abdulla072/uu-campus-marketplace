const categories=['Books','Calculators','Electronics','Bags','Clothing','Stationery','Accessories','Others'];
const icons=['📚','🧮','🎧','🎒','👕','✏️','⌚','📦'];
const departments=['CSE','EEE','BBA','English','Textile Engineering','Law'];
const conditions=['Like new','Good','Fair'];
const sampleProducts=[
 ['Introduction to Algorithms',850,'Books','Good','CSE','📗'],
 ['Casio Scientific Calculator',1250,'Calculators','Like new','EEE','🧮'],
 ['Wireless Headphones',650,'Electronics','Good','CSE','🎧'],
 ['Campus Laptop Backpack',900,'Bags','Like new','BBA','🎒'],
 ['Black Hoodie',450,'Clothing','Good','English','👕'],
 ['Engineering Drawing Kit',350,'Stationery','Good','EEE','✏️'],
 ['Digital Watch',550,'Accessories','Fair','Law','⌚'],
 ['Desk Study Lamp',750,'Others','Like new','Textile Engineering','💡'],
 ['Discrete Mathematics',400,'Books','Good','CSE','📘'],
 ['USB Keyboard',700,'Electronics','Fair','CSE','⌨️'],
 ['Graph Notebook Set',190,'Stationery','Like new','BBA','📒'],
 ['Canvas Tote Bag',290,'Bags','Good','English','👜']
].map(([title,price,category,condition,department,icon],i)=>({id:i+1,title,price,category,condition,department,icon,description:'Sample listing for '+title+'. Inspect the item before exchanging on campus.',seller:'Demo student '+(i+1),status:i===10?'Sold':'Available',owner:false,created:12-i}));

// 1. Create a Blob from data (e.g., a string, JSON, or byte array)
const data = "Hello, world!";
const blob = new Blob([data], { type: "text/plain" });

// 2. Generate the Blob URL
const blobUrl = URL.createObjectURL(blob);

console.log(blobUrl); // Output: blob:https://example.com

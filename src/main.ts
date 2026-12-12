import { createApp } from "vue";
import App from "./App.vue";
import { error } from "./api";
const app = createApp(App);
app.config.errorHandler = (e) => {
  error.value = String(e);
};
app.mount("#app");

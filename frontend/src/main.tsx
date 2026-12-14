import React from "react";
import ReactDOM from "react-dom/client";

import { Authenticator } from "@aws-amplify/ui-react";

import "@aws-amplify/ui-react/styles.css";

import "./auth";
import "./index.css";

import App from "./App";

ReactDOM.createRoot(
  document.getElementById("root")!
).render(
  <React.StrictMode>

    <Authenticator
      hideSignUp
      loginMechanisms={["email"]}
    >

      {({ signOut, user }) => (

        <App
          email={
            user?.signInDetails?.loginId
            || user?.username
            || "Employee"
          }
          onSignOut={signOut}
        />

      )}

    </Authenticator>

  </React.StrictMode>
);
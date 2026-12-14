import { Amplify } from "aws-amplify";

import { cognitoUserPoolsTokenProvider }
  from "aws-amplify/auth/cognito";

import { sessionStorage } from "aws-amplify/utils";


Amplify.configure({
  Auth: {
    Cognito: {
      userPoolId:
        import.meta.env.VITE_COGNITO_USER_POOL_ID,

      userPoolClientId:
        import.meta.env.VITE_COGNITO_CLIENT_ID
    }
  }
});


cognitoUserPoolsTokenProvider.setKeyValueStorage(
  sessionStorage
);
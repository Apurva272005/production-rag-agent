const signIn = document.getElementById("clerk-sign-in");
const statusText = document.getElementById("sign-in-status");
const { returnUrl, callbackUrl, jwtTemplate, forceSignOut } = signIn.dataset;

async function startSignIn() {
  try {
    await Clerk.load({
      ui: { ClerkUI: window.__internal_ClerkUICtor },
      localization: {
        signIn: {
          start: {
            title: "Sign in",
            subtitle: "Use your institute account to sign in or create an account.",
          },
        },
      },
      appearance: {
        options: { socialButtonsVariant: "blockButton" },
        variables: {
          colorPrimary: "#5936c4",
          colorBackground: "#ffffff",
          colorInput: "#faf8fd",
          colorBorder: "#e2dcec",
          colorForeground: "#201a31",
          colorMutedForeground: "#5f586e",
          borderRadius: "0.75rem",
          fontFamily: "system-ui, sans-serif",
        },
        elements: {
          cardBox: "institute-clerk-box",
          headerTitle: "institute-clerk-title",
          socialButtonsBlockButton: "institute-clerk-control",
          formButtonPrimary: "institute-clerk-control",
          formFieldInput: "institute-clerk-control",
        },
      },
    });

    if (forceSignOut === "true" && Clerk.session) await Clerk.signOut();
    if (!Clerk.session) {
      Clerk.mountSignIn(signIn, {
        withSignUp: true,
        transferable: true,
        signInForceRedirectUrl: callbackUrl,
        signInFallbackRedirectUrl: callbackUrl,
        signUpForceRedirectUrl: callbackUrl,
        signUpFallbackRedirectUrl: callbackUrl,
      });
      statusText.hidden = true;
      return;
    }

    const token = await Clerk.session.getToken({ template: jwtTemplate });
    if (!token) throw new Error("Clerk did not return a session token.");
    const destination = new URL(returnUrl);
    destination.searchParams.set("clerk_token", token);
    window.location.replace(destination);
  } catch {
    statusText.textContent = "Secure sign-in could not load. Refresh the page to try again.";
    statusText.classList.add("sign-in-error");
  }
}

startSignIn();

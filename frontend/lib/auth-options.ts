import { randomUUID } from "crypto";
import type { NextAuthOptions } from "next-auth";
import GitHub from "next-auth/providers/github";
import jwt from "jsonwebtoken";

const secret = process.env.NEXTAUTH_SECRET!;

type GithubProfile = { sub?: string; email?: string; name?: string; picture?: string; avatar_url?: string };

function buildBackendToken(profile: {
  id?: string | number;
  sub?: string;
  email?: string | null;
  name?: string | null;
  picture?: string | null;
  avatar_url?: string | null;
}) {
  const sub = String(profile.sub ?? profile.id ?? randomUUID());
  return jwt.sign(
    {
      sub,
      email: profile.email ?? "",
      name: profile.name ?? "User",
      picture: (profile as { picture?: string }).picture ?? profile.avatar_url ?? "",
    },
    secret,
    { algorithm: "HS256", expiresIn: "7d" }
  );
}

export const authOptions: NextAuthOptions = {
  secret,
  pages: { signIn: "/login" },
  session: { strategy: "jwt", maxAge: 60 * 60 * 24 * 7 },
  providers: [
    GitHub({
      clientId: process.env.GITHUB_ID ?? process.env.GITHUB_CLIENT_ID!,
      clientSecret: process.env.GITHUB_SECRET ?? process.env.GITHUB_CLIENT_SECRET!,
    }),
  ],
  callbacks: {
    async jwt({ token, account, profile }) {
      const t = token as { backendToken?: string; sub?: string; email?: string; name?: string; picture?: string };
      const p = profile as GithubProfile | undefined;
      if (account && p) {
        t.backendToken = buildBackendToken({
          id: p.sub,
          sub: p.sub,
          email: p.email,
          name: p.name,
          picture: p.picture,
          avatar_url: p.avatar_url,
        });
      } else if (account && !t.backendToken) {
        t.backendToken = buildBackendToken({
          sub: t.sub,
          id: t.sub,
          email: t.email,
          name: t.name,
          picture: t.picture,
        });
      } else if (!t.backendToken && t.sub) {
        t.backendToken = buildBackendToken({
          sub: t.sub,
          id: t.sub,
          email: t.email,
          name: t.name,
          picture: t.picture,
        });
      }
      return token;
    },
    async session({ session, token }) {
      const t = token as { backendToken?: string };
      if (t.backendToken) {
        session.backendToken = t.backendToken;
      }
      return session;
    },
  },
};

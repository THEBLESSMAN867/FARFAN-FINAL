#!/usr/bin/env python3
"""
CLI tool for managing authentication tokens and users.
"""

import sys
import argparse
import json
from datetime import datetime, timedelta
from typing import List

from .models import UserRole
from .providers import AuthProviderFactory
from .utils import TokenGenerator, AuthUtils
from config_consolidated.settings import get_settings


def create_token_command(args):
    """Create a new authentication token"""
    settings = get_settings()
    
    provider = AuthProviderFactory.create_token_provider(
        secret_key=settings.security.token_secret,
        algorithm=settings.security.jwt_algorithm,
        token_expiration=settings.security.jwt_expiration
    )
    
    # Parse roles
    roles = []
    if args.roles:
        for role_str in args.roles:
            try:
                roles.append(UserRole(role_str))
            except ValueError:
                print(f"Invalid role: {role_str}")
                print(f"Valid roles: {[r.value for r in UserRole]}")
                sys.exit(1)
    else:
        roles = [UserRole.USER]
    
    # Parse permissions
    permissions = args.permissions.split(',') if args.permissions else []
    
    # Set expiration
    expires_in = args.expires_in or settings.security.jwt_expiration
    
    # Create token
    token = provider.create_token(
        user_id=args.user_id,
        email=args.email,
        roles=roles,
        permissions=permissions,
        expires_in=expires_in
    )
    
    # Output result
    result = {
        "token": token,
        "user_id": args.user_id,
        "email": args.email,
        "roles": [r.value for r in roles],
        "permissions": permissions,
        "expires_at": (datetime.utcnow() + timedelta(seconds=expires_in)).isoformat(),
        "algorithm": settings.security.jwt_algorithm
    }
    
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print(f"Token created successfully!")
        print(f"Token: {token}")
        print(f"User ID: {args.user_id}")
        print(f"Email: {args.email}")
        print(f"Roles: {', '.join(r.value for r in roles)}")
        print(f"Permissions: {', '.join(permissions)}")
        print(f"Expires at: {result['expires_at']}")
    
    return result


def verify_token_command(args):
    """Verify an authentication token"""
    settings = get_settings()
    
    provider = AuthProviderFactory.create_token_provider(
        secret_key=settings.security.token_secret,
        algorithm=settings.security.jwt_algorithm,
        token_expiration=settings.security.jwt_expiration
    )
    
    try:
        import asyncio
        auth_context = asyncio.run(provider.authenticate(args.token))
        
        result = {
            "valid": True,
            "user_id": auth_context.user.user_id,
            "email": auth_context.user.email,
            "roles": [r.value for r in auth_context.user.roles],
            "permissions": auth_context.user.permissions,
            "expires_at": auth_context.expires_at.isoformat() if auth_context.expires_at else None,
            "authenticated_at": auth_context.authenticated_at.isoformat(),
            "provider": auth_context.user.provider.value
        }
        
        if args.json:
            print(json.dumps(result, indent=2))
        else:
            print("Token is valid!")
            print(f"User ID: {result['user_id']}")
            print(f"Email: {result['email']}")
            print(f"Roles: {', '.join(result['roles'])}")
            print(f"Permissions: {', '.join(result['permissions'])}")
            if result['expires_at']:
                print(f"Expires at: {result['expires_at']}")
        
        return result
        
    except Exception as e:
        result = {
            "valid": False,
            "error": str(e)
        }
        
        if args.json:
            print(json.dumps(result, indent=2))
        else:
            print(f"Token is invalid: {str(e)}")
        
        sys.exit(1)


def generate_secret_command(args):
    """Generate a new secret key"""
    secret = TokenGenerator.generate_secret_key(args.length)
    
    result = {
        "secret_key": secret,
        "length": args.length
    }
    
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print(f"Generated secret key:")
        print(secret)
    
    return result


def main():
    """Main CLI entry point"""
    parser = argparse.ArgumentParser(description="PDT Authentication CLI")
    parser.add_argument('--json', action='store_true', help='Output in JSON format')
    
    subparsers = parser.add_subparsers(dest='command', help='Available commands')
    
    # Create token command
    create_parser = subparsers.add_parser('create-token', help='Create a new authentication token')
    create_parser.add_argument('user_id', help='User identifier')
    create_parser.add_argument('--email', help='User email address')
    create_parser.add_argument('--roles', nargs='+', help='User roles (admin, user, readonly)')
    create_parser.add_argument('--permissions', help='Comma-separated list of permissions')
    create_parser.add_argument('--expires-in', type=int, help='Token expiration time in seconds')
    
    # Verify token command
    verify_parser = subparsers.add_parser('verify-token', help='Verify an authentication token')
    verify_parser.add_argument('token', help='Token to verify')
    
    # Generate secret command
    secret_parser = subparsers.add_parser('generate-secret', help='Generate a new secret key')
    secret_parser.add_argument('--length', type=int, default=64, help='Secret key length')
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        sys.exit(1)
    
    try:
        if args.command == 'create-token':
            create_token_command(args)
        elif args.command == 'verify-token':
            verify_token_command(args)
        elif args.command == 'generate-secret':
            generate_secret_command(args)
        else:
            parser.print_help()
            sys.exit(1)
    except KeyboardInterrupt:
        print("\nOperation cancelled.")
        sys.exit(1)
    except Exception as e:
        print(f"Error: {str(e)}")
        sys.exit(1)


if __name__ == '__main__':
    main()
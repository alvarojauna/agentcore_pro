
#!/usr/bin/env python3
"""
Manage users in Customer Support Cognito User Pool

Usage:
    # Add a new customer
    python add_user.py add --email maria@example.com --group customer

    # Add a new admin
    python add_user.py add --email super@example.com --group admin

    # List all users
    python add_user.py list

    # Delete a user
    python add_user.py delete --email maria@example.com
"""

import argparse
import sys
import boto3
from botocore.exceptions import ClientError


def get_user_pool_id():
    """Get Cognito User Pool ID from SSM"""
    ssm = boto3.client('ssm')
    try:
        response = ssm.get_parameter(
            Name='/app/customersupport/agentcore/pool_id'
        )
        return response['Parameter']['Value']
    except Exception as e:
        print(f"❌ Error getting User Pool ID: {e}")
        print("   Make sure infrastructure is deployed first")
        sys.exit(1)


def create_user(pool_id, email, temp_password, group):
    """Create user in Cognito and add to group"""
    cognito = boto3.client('cognito-idp')

    try:
        # 1. Create user
        print(f"📝 Creating user: {email}")
        response = cognito.admin_create_user(
            UserPoolId=pool_id,
            Username=email,
            UserAttributes=[
                {'Name': 'email', 'Value': email},
                {'Name': 'email_verified', 'Value': 'true'},
            ],
            TemporaryPassword=temp_password,
            MessageAction='SUPPRESS',  # No enviar email automático
        )

        print(f"✅ User created: {email}")

        # 2. Add to group
        print(f"👥 Adding user to group: {group}")
        cognito.admin_add_user_to_group(
            UserPoolId=pool_id,
            Username=email,
            GroupName=group
        )

        print(f"✅ User added to group: {group}")

        # 3. Ask for permanent password
        print()
        set_permanent = input(
            f"Set permanent password for {email}? (y/N): "
        ).strip().lower()

        if set_permanent == 'y':
            while True:
                permanent_password = input(
                    f"Enter permanent password (min 8 chars): "
                ).strip()

                if len(permanent_password) < 8:
                    print("⚠️  Password must be at least 8 characters")
                    continue

                confirm_password = input(
                    f"Confirm password: "
                ).strip()

                if permanent_password != confirm_password:
                    print("⚠️  Passwords don't match, try again")
                    continue

                cognito.admin_set_user_password(
                    UserPoolId=pool_id,
                    Username=email,
                    Password=permanent_password,
                    Permanent=True
                )
                print(f"✅ Permanent password set")
                break
        else:
            print(f"⚠️  User must change password on first login")
            print(f"   Temporary password: {temp_password}")

        print(f"\n🎉 User {email} successfully created!")
        print(f"   Group: {group}")
        print_login_url()

        return True

    except ClientError as e:
        if e.response['Error']['Code'] == 'UsernameExistsException':
            print(f"⚠️  User {email} already exists")

            # Offer to add to group if not already in it
            try:
                cognito.admin_add_user_to_group(
                    UserPoolId=pool_id,
                    Username=email,
                    GroupName=group
                )
                print(f"✅ User added to group: {group}")
                return True
            except ClientError as e2:
                if 'already a member' in str(e2).lower():
                    print(f"ℹ️  User is already in group {group}")
                    return True
                else:
                    print(f"❌ Error adding to group: {e2}")
                    return False
        else:
            print(f"❌ Error creating user: {e}")
            return False


def list_users(pool_id):
    """List all users in the User Pool"""
    cognito = boto3.client('cognito-idp')

    print("\n📋 Current Users")
    print("=" * 80)

    try:
        paginator = cognito.get_paginator('list_users')
        page_iterator = paginator.paginate(
            UserPoolId=pool_id,
            AttributesToGet=['email'],
        )

        user_count = 0
        for page in page_iterator:
            for user in page['Users']:
                user_count += 1
                username = user['Username']
                email = next(
                    (attr['Value'] for attr in user['Attributes'] if attr['Name'] == 'email'),
                    'N/A'
                )
                status = user['UserStatus']
                created = user['UserCreateDate'].strftime('%Y-%m-%d %H:%M')

                # Get groups
                groups_response = cognito.admin_list_groups_for_user(
                    UserPoolId=pool_id,
                    Username=username
                )
                groups = [g['GroupName'] for g in groups_response['Groups']]

                print(f"\n{user_count}. {email}")
                print(f"   Status:  {status}")
                print(f"   Groups:  {', '.join(groups) if groups else 'None'}")
                print(f"   Created: {created}")

        if user_count == 0:
            print("\nNo users found")
        else:
            print(f"\n{'-' * 80}")
            print(f"Total: {user_count} user(s)")

    except Exception as e:
        print(f"❌ Error listing users: {e}")


def delete_user(pool_id, email):
    """Delete a user from the User Pool"""
    cognito = boto3.client('cognito-idp')

    print(f"🗑️  Deleting user: {email}")

    # Confirm deletion
    confirm = input(
        f"⚠️  Are you sure you want to delete {email}? (yes/no): "
    ).strip().lower()

    if confirm != 'yes':
        print("❌ Deletion cancelled")
        return False

    try:
        cognito.admin_delete_user(
            UserPoolId=pool_id,
            Username=email
        )
        print(f"✅ User {email} deleted successfully")
        return True

    except ClientError as e:
        if e.response['Error']['Code'] == 'UserNotFoundException':
            print(f"⚠️  User {email} not found")
        else:
            print(f"❌ Error deleting user: {e}")
        return False


def print_login_url():
    """Print the Cognito login URL"""
    ssm = boto3.client('ssm')
    try:
        domain = ssm.get_parameter(
            Name='/app/customersupport/agentcore/cognito_domain'
        )['Parameter']['Value']
        print(f"\n🌐 Login URL: {domain}/login")
    except Exception:
        pass


def main():
    parser = argparse.ArgumentParser(
        description='Manage users in Customer Support Cognito User Pool',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Add a customer user
  python add_user.py add --email maria@example.com --group customer

  # Add an admin user
  python add_user.py add --email super@example.com --group admin

  # List all users
  python add_user.py list

  # Delete a user
  python add_user.py delete --email maria@example.com
        """
    )

    subparsers = parser.add_subparsers(dest='command', help='Commands')

    # Add user command
    add_parser = subparsers.add_parser('add', help='Add a new user')
    add_parser.add_argument('--email', required=True, help='User email address')
    add_parser.add_argument(
        '--group',
        choices=['customer', 'admin'],
        default='customer',
        help='User group (default: customer)'
    )
    add_parser.add_argument(
        '--temp-password',
        default='TempPass123!',
        help='Temporary password (default: TempPass123!)'
    )

    # List users command
    list_parser = subparsers.add_parser('list', help='List all users')

    # Delete user command
    delete_parser = subparsers.add_parser('delete', help='Delete a user')
    delete_parser.add_argument('--email', required=True, help='User email to delete')

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        sys.exit(1)

    # Get User Pool ID
    pool_id = get_user_pool_id()
    print(f"🔑 Using User Pool: {pool_id}\n")

    if args.command == 'add':
        create_user(pool_id, args.email, args.temp_password, args.group)
    elif args.command == 'list':
        list_users(pool_id)
    elif args.command == 'delete':
        delete_user(pool_id, args.email)


if __name__ == '__main__':
    main()

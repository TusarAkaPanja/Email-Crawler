#!/bin/bash

# Exit on any error
set -e

echo "🚀 Starting CliniDent Core Services API..."

# Function to test Django application
test_django_health() {
    echo "🔍 Testing Django application..."
    if python manage.py check; then
        echo "✅ Django application is healthy"
        return 0
    else
        echo "❌ Django application is not healthy"
        exit 1
    fi
}

# Function to test Django database connection
test_django_db() {
    echo "🔍 Testing Django database connection..."
    
    if python manage.py check --database default; then
        echo "✅ Django database connection successful"
        return 0
    else
        echo "❌ Django database connection failed"
        exit 1
    fi
}

# Function to run migrate
run_migrate() {
    echo "🔄 Running migrations..."
    if python manage.py migrate; then
        echo "✅ Migrations completed successfully"
    else
        echo "❌ Migrations failed"
        exit 1
    fi
}   
# Function to setup initial roles
setup_roles() {
    echo "👥 Setting up initial roles..."
    
    if python manage.py setup_initial_roles; then
        echo "✅ Initial roles setup completed"
    else
        echo "⚠️  Warning: Initial roles setup failed, but continuing..."
    fi
}

# Function to setup world data
setup_world_data() {
    echo "🌍 Setting up world data..."
    
    if python manage.py populate_world_data --data-type=all; then
        echo "✅ World data setup completed"
    else
        echo "⚠️  Warning: World data setup failed, but continuing..."
    fi
}

# Function to create superadmin user
create_superadmin() {
    echo "🔐 Creating superadmin user..."
    
    if python manage.py create_superadmin \
        --email="superadmin@baseel.com" \
        --password="Password@123" \
        --first-name="Super" \
        --last-name="Admin" \
        --update-existing; then
        echo "✅ Superadmin user created/updated successfully"
    else
        echo "⚠️  Warning: Superadmin creation failed, but continuing..."
    fi
}

# Function to collect static files
collect_static() {
    echo "📁 Collecting static files..."
    
    if python manage.py collectstatic --noinput; then
        echo "✅ Static files collected successfully"
    else
        echo "⚠️  Warning: Static files collection failed, but continuing..."
    fi
}

# Main execution
main() {
    echo "🏥 CliniDent Core Services API v0.1"
    echo "=================================="

    # Test django application
    test_django_health
    
    # Test Django database connection
    test_django_db
    
    # Run migrations
    run_migrate
    
    # Setup initial roles
    setup_roles
    
    # Setup world data
    setup_world_data
    
    # Create superadmin user
    create_superadmin
    
    # Collect static files
    collect_static
    
    echo "🎉 Initialization completed successfully!"
    echo "📧 Superadmin Email: superadmin@baseel.com"
    echo "🔑 Superadmin Password: Password@123"
    echo "⚠️  Please change the default password after first login!"
    echo "🚀 Starting server on port 8000..."
    echo "=================================="
    
    # Execute the command passed to the script
    exec "$@"
}

# Run main function
main "$@" 
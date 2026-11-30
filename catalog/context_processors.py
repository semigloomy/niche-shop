def cart_and_favorites(request):
    cart = request.session.get('cart', {})
    favorites = request.session.get('favorites', [])
    return {
        'cart_count': sum(cart.values()),
        'favorites_count': len(favorites),
    }
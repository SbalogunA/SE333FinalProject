// Sodiq Balogun
package org.apache.commons.lang3;

import org.apache.commons.lang3.reflect.TypeUtils;
import org.junit.Test;

import java.lang.reflect.*;
import java.util.List;
import java.util.Map;

import static org.junit.Assert.*;

/** Added for extra coverage */

public class TypeUtilsWildcardAndBoundsTest {

    static class Box {
        List<? extends Number> up;
        List<? super Integer> down;
    }

    private static WildcardType wildcardFromField(String fieldName) throws Exception {
        Field f = Box.class.getDeclaredField(fieldName);
        ParameterizedType pt = (ParameterizedType) f.getGenericType();   // List<? ... >
        Type arg = pt.getActualTypeArguments()[0];                       // ? extends/super ...
        return (WildcardType) arg;
    }

    @Test
    public void getImplicitUpperBounds_andLowerBounds_fromRealWildcards() throws Exception {
        WildcardType up = wildcardFromField("up");
        WildcardType down = wildcardFromField("down");

        // Upper bounds of "? extends Number" -> [Number]
        Type[] uppers = TypeUtils.getImplicitUpperBounds(up);
        assertEquals(1, uppers.length);
        assertEquals(Number.class, uppers[0]);

        // Lower bounds of "? super Integer" -> [Integer]
        Type[] lowers = TypeUtils.getImplicitLowerBounds(down);
        assertEquals(1, lowers.length);
        assertEquals(Integer.class, lowers[0]);
    }

    @Test
    public void normalizeUpperBounds_collapsesRedundantBounds() {
        // {Integer, Number} should normalize to {Number}
        Type[] input = new Type[]{Integer.class, Number.class};
        Type[] normalized = TypeUtils.normalizeUpperBounds(input);
        assertArrayEquals(new Type[]{Number.class}, normalized);
    }

    interface Pair<L, R> {
    }

    static class IntStringPair implements Pair<Integer, String> {
    }

    @Test
    public void getTypeArguments_onInterfaceHierarchy_resolvesAllTypeVars() {
        Map<TypeVariable<?>, Type> m = TypeUtils.getTypeArguments(IntStringPair.class, Pair.class);
        TypeVariable<?>[] vars = Pair.class.getTypeParameters();
        assertEquals(Integer.class, m.get(vars[0]));
        assertEquals(String.class, m.get(vars[1]));
    }

    @Test
    public void isAssignable_withWildcards_andVariables_basicPaths() throws Exception {
        // List<? extends Number> should be assignable to List<? extends Object> view
        WildcardType up = wildcardFromField("up");
        ParameterizedType listOfExtendsNumber =
                (ParameterizedType) Box.class.getDeclaredField("up").getGenericType();

        // Craft List<? extends Object> by swapping the wildcard bound
        WildcardType objectUpper = new WildcardType() {
            @Override
            public Type[] getUpperBounds() {
                return new Type[]{Object.class};
            }

            @Override
            public Type[] getLowerBounds() {
                return new Type[0];
            }

            @Override
            public String getTypeName() {
                return "? extends Object";
            }
        };
        ParameterizedType listOfExtendsObject = new ParameterizedType() {
            @Override
            public Type[] getActualTypeArguments() {
                return new Type[]{objectUpper};
            }

            @Override
            public Type getRawType() {
                return List.class;
            }

            @Override
            public Type getOwnerType() {
                return null;
            }
        };

        assertTrue("List<? extends Number> -> List<? extends Object>",
                TypeUtils.isAssignable(listOfExtendsNumber, listOfExtendsObject));
        assertFalse("Reverse should not hold",
                TypeUtils.isAssignable(listOfExtendsObject, listOfExtendsNumber));
    }
}
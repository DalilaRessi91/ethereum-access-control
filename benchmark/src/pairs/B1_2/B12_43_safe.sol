// SPDX-License-Identifier: MIT
pragma solidity 0.8.19;

contract BurnableToken {
    mapping(address => uint256) public balanceOf;
    mapping(address => mapping(address => uint256)) public _allowances;
    uint256 public totalSupply;

    constructor(uint256 supply) {
        balanceOf[msg.sender] = supply;
        totalSupply = supply;
    }

    function approve(address spender, uint256 amount) external returns (bool) {
        _allowances[msg.sender][spender] = amount;
        return true;
    }

    function transfer(address to, uint256 amount) external returns (bool) {
        balanceOf[msg.sender] -= amount;
        balanceOf[to] += amount;
        return true;
    }

    // burns tokens of `from` using the allowance `from` granted to the caller
    function burnFrom(address from, uint256 amount) external {
        require(_allowances[from][msg.sender] >= amount, "burn amount exceeds allowance");
        _allowances[from][msg.sender] -= amount;
        _burn(from, amount);
    }

    function _burn(address from, uint256 amount) internal {
        balanceOf[from] -= amount;
        totalSupply -= amount;
    }
}
